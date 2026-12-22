"""SQLite-backed customer ticket desk and staff refund decisions."""

from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from threading import RLock
from typing import Any

from copilot.safety import SECRET_REFERENCE, mask_pii
from copilot.logs import _redact_secrets, log_event
from copilot.store import TICKET_CATEGORIES, Store, normalize_order_id
from copilot.triage import LEGAL_WORDS, SAFETY_WORDS, _word_pattern

REASONS = {
    "not_found": "normal",
    "asked_for_human": "normal",
    "refund_review": "high",
    "safety": "urgent",
    "legal": "high",
    "chat_flagged": "high",
    "tool_error": "normal",
}
STATUSES = {"open", "in_progress", "waiting_on_customer", "resolved", "closed"}
MOVES = {
    "open": {"in_progress", "waiting_on_customer", "resolved"},
    "in_progress": {"waiting_on_customer", "resolved"},
    "waiting_on_customer": {"in_progress", "resolved"},
    "resolved": {"closed", "in_progress"},
    "closed": set(),
}
PRIORITY_RANK = {"low": 0, "normal": 1, "high": 2, "urgent": 3}
_HUMAN_REQUESTS = (
    "human", "real person", "talk to someone", "talk to a person", "customer care",
    "manager", "agent se baat", "insaan se baat", "kisi se baat", "banday se baat",
)
_HANDOVER_PATTERNS = (
    ("safety", _word_pattern(SAFETY_WORDS)), ("legal", _word_pattern(LEGAL_WORDS)),
    ("asked_for_human", _word_pattern(_HUMAN_REQUESTS)),
)


def detect_handover(text: str) -> str | None:
    """Find safety, legal or explicit requests for a human in a message."""
    return next((reason for reason, pattern in _HANDOVER_PATTERNS if pattern.search(text)), None)


def _mask_ticket_text(text: str) -> str:
    return _redact_secrets(mask_pii(text)).replace(SECRET_REFERENCE, "[REDACTED]")


class TicketDesk:
    """Ticket persistence and staff workflow backed by SQLite."""

    def __init__(self, db_path: str | Path = ":memory:", log_path: str | None = None) -> None:
        self.db_path = db_path
        self.log_path = log_path
        self._lock = RLock()
        if db_path != ":memory:":
            Path(db_path).parent.mkdir(parents=True, exist_ok=True)
        self.connection = sqlite3.connect(db_path, check_same_thread=False)
        self.connection.row_factory = sqlite3.Row
        self.connection.execute(
            """CREATE TABLE IF NOT EXISTS tickets (
                seq INTEGER PRIMARY KEY AUTOINCREMENT, ticket_id TEXT UNIQUE NOT NULL,
                customer_id TEXT NOT NULL, order_id TEXT, category TEXT NOT NULL,
                priority TEXT NOT NULL, status TEXT NOT NULL, reason TEXT NOT NULL,
                summary TEXT NOT NULL, chat_summary TEXT NOT NULL, language TEXT NOT NULL DEFAULT 'english',
                needs_human INTEGER NOT NULL DEFAULT 0, created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL, staff_reply TEXT NOT NULL DEFAULT '',
                internal_note TEXT NOT NULL DEFAULT '', refund_json TEXT
            )"""
        )
        columns = {row[1] for row in self.connection.execute("PRAGMA table_info(tickets)")}
        if "language" not in columns:
            self.connection.execute("ALTER TABLE tickets ADD COLUMN language TEXT NOT NULL DEFAULT 'english'")
        if "needs_human" not in columns:
            self.connection.execute("ALTER TABLE tickets ADD COLUMN needs_human INTEGER NOT NULL DEFAULT 0")
        self.connection.execute("CREATE TABLE IF NOT EXISTS refund_claims (ticket_id TEXT PRIMARY KEY)")
        self.connection.commit()

    def _log(self, event: str, **fields: Any) -> None:
        if self.log_path:
            log_event(self.log_path, event, **fields)

    def create(self, customer_id: str, reason: str, summary: str, category: str = "other", priority: str | None = None, order_id: str | None = None, chat_summary: str = "", refund: dict[str, Any] | None = None, language: str = "english", needs_human: bool = False) -> dict[str, Any]:
        if reason not in REASONS:
            return {"ok": False, "error": "Unknown ticket reason."}
        if category not in TICKET_CATEGORIES:
            return {"ok": False, "error": "Unknown ticket category."}
        if order_id is not None and normalize_order_id(order_id) is None:
            return {"ok": False, "error": "Invalid order ID."}
        order_id = normalize_order_id(order_id)
        cleaned = _mask_ticket_text(" ".join(summary.split()))
        if not 1 <= len(cleaned) <= 200:
            return {"ok": False, "error": "Summary must be 1 to 200 characters."}
        priority = priority if priority in PRIORITY_RANK else REASONS[reason]
        if PRIORITY_RANK[REASONS[reason]] > PRIORITY_RANK[priority]:
            priority = REASONS[reason]
        with self._lock, self.connection:
            self.connection.execute("BEGIN IMMEDIATE")
            result = self._create(customer_id, reason, cleaned, category, priority, order_id, chat_summary, refund, language, needs_human)
        event = "ticket_updated" if result["existing"] else "ticket_created"
        self._log(event, customer_id=customer_id, ticket_id=result["ticket_id"], reason=reason,
                  status=result["status"], priority=priority)
        return result

    def _create(self, customer_id: str, reason: str, cleaned: str, category: str, priority: str,
                order_id: str | None, chat_summary: str, refund: dict[str, Any] | None,
                language: str, needs_human: bool) -> dict[str, Any]:
        existing_query = "SELECT * FROM tickets WHERE customer_id=? AND status NOT IN ('resolved','closed') AND "
        if order_id:
            row = self.connection.execute(existing_query + "order_id=?", (customer_id, order_id)).fetchone()
        else:
            row = self.connection.execute(existing_query + "order_id IS NULL AND reason=?", (customer_id, reason)).fetchone()
        now = datetime.now(timezone.utc).isoformat()
        if row:
            note = (row["internal_note"] + "\n" + cleaned).strip()
            elevated = max((row["priority"], priority), key=PRIORITY_RANK.__getitem__)
            self.connection.execute(
                "UPDATE tickets SET internal_note=?, updated_at=?, priority=?, language=?, needs_human=? WHERE ticket_id=?",
                (note[:5000], now, elevated, language, int(needs_human or row["needs_human"]), row["ticket_id"]),
            )
            if refund and not row["refund_json"]:
                self.connection.execute(
                    "UPDATE tickets SET reason='refund_review', category='refund', refund_json=? WHERE ticket_id=?",
                    (json.dumps(refund), row["ticket_id"]),
                )
            return {"ok": True, "ticket_id": row["ticket_id"], "status": row["status"], "existing": True}
        seq = self.connection.execute("SELECT COALESCE(MAX(seq),0)+1 FROM tickets").fetchone()[0]
        ticket_id = f"T-{seq:04d}"
        self.connection.execute(
            "INSERT INTO tickets(ticket_id,customer_id,order_id,category,priority,status,reason,summary,chat_summary,language,needs_human,created_at,updated_at,refund_json) VALUES(?,?,?,?,?,'open',?,?,?,?,?,?,?,?)",
            (ticket_id, customer_id, order_id, category, priority, reason, cleaned, _mask_ticket_text(chat_summary)[:500], language, int(needs_human), now, now, json.dumps(refund) if refund else None),
        )
        return {"ok": True, "ticket_id": ticket_id, "status": "open", "existing": False}

    @staticmethod
    def _dict(row: sqlite3.Row) -> dict[str, Any]:
        item = dict(row)
        raw = item.pop("refund_json")
        item["refund"] = json.loads(raw) if raw else None
        item["needs_human"] = bool(item["needs_human"])
        return item

    def get(self, ticket_id: str) -> dict[str, Any] | None:
        row = self.connection.execute("SELECT * FROM tickets WHERE ticket_id=?", (ticket_id,)).fetchone()
        return self._dict(row) if row else None

    def for_customer(self, customer_id: str) -> list[dict[str, Any]]:
        rows = self.connection.execute("SELECT ticket_id,status,summary,order_id,staff_reply FROM tickets WHERE customer_id=? ORDER BY seq", (customer_id,)).fetchall()
        return [dict(row) for row in rows]

    def open_tickets(self) -> list[dict[str, Any]]:
        rows = self.connection.execute("SELECT * FROM tickets WHERE status NOT IN ('resolved','closed') ORDER BY CASE priority WHEN 'urgent' THEN 0 WHEN 'high' THEN 1 WHEN 'normal' THEN 2 ELSE 3 END, seq").fetchall()
        return [self._dict(row) for row in rows]

    def set_status(self, ticket_id: str, status: str) -> dict[str, Any]:
        ticket = self.get(ticket_id)
        if ticket is None:
            return {"ok": False, "error": "Ticket not found."}
        if status not in MOVES.get(ticket["status"], set()):
            return {"ok": False, "error": f"Cannot move ticket from {ticket['status']} to {status}."}
        with self._lock, self.connection:
            updated = self.connection.execute(
                "UPDATE tickets SET status=?,updated_at=? WHERE ticket_id=? AND status=? "
                "AND NOT EXISTS (SELECT 1 FROM refund_claims WHERE ticket_id=?)",
                (status, datetime.now(timezone.utc).isoformat(), ticket_id, ticket["status"], ticket_id),
            ).rowcount
        if not updated:
            return {"ok": False, "error": "Ticket changed before the update."}
        self._log("ticket_updated", ticket_id=ticket_id, status=status, customer_id=ticket["customer_id"])
        return {"ok": True}

    def reply(self, ticket_id: str, text: str) -> dict[str, Any]:
        ticket = self.get(ticket_id)
        if not ticket or (ticket["status"] != "waiting_on_customer" and "waiting_on_customer" not in MOVES[ticket["status"]]):
            return {"ok": False, "error": "Ticket cannot receive a staff reply in its current state."}
        with self._lock, self.connection:
            updated = self.connection.execute(
                "UPDATE tickets SET staff_reply=?,status='waiting_on_customer',updated_at=? "
                "WHERE ticket_id=? AND status=? AND NOT EXISTS (SELECT 1 FROM refund_claims WHERE ticket_id=?)",
                (_mask_ticket_text(text)[:500], datetime.now(timezone.utc).isoformat(), ticket_id, ticket["status"], ticket_id),
            ).rowcount
        if not updated:
            return {"ok": False, "error": "Ticket changed before the reply."}
        self._log("ticket_updated", ticket_id=ticket_id, status="waiting_on_customer", customer_id=ticket["customer_id"])
        return {"ok": True}

    def add_note(self, ticket_id: str, text: str) -> dict[str, Any]:
        ticket = self.get(ticket_id)
        if not ticket:
            return {"ok": False, "error": "Ticket not found."}
        note = (ticket["internal_note"] + "\n" + _mask_ticket_text(text)).strip()
        self.connection.execute("UPDATE tickets SET internal_note=?,updated_at=? WHERE ticket_id=?", (note[:5000], datetime.now(timezone.utc).isoformat(), ticket_id))
        self.connection.commit()
        return {"ok": True}


def approve_refund_ticket(desk: TicketDesk, store: Store, ticket_id: str) -> dict[str, Any]:
    ticket = desk.get(ticket_id)
    if not ticket or ticket["reason"] != "refund_review" or not ticket["refund"] or "resolved" not in MOVES[ticket["status"]]:
        return {"ok": False, "error": "Refund ticket not found."}
    with desk._lock, desk.connection:
        claimed = desk.connection.execute(
            "INSERT OR IGNORE INTO refund_claims SELECT ticket_id FROM tickets "
            "WHERE ticket_id=? AND status=? AND reason='refund_review'", (ticket_id, ticket["status"]),
        ).rowcount
    if not claimed:
        return {"ok": False, "error": "Refund ticket already changed or is being processed."}
    refund = ticket["refund"]
    try:
        result = store.issue_refund(ticket["order_id"], refund["sku"], refund["refund_reason"])
    except Exception:
        with desk._lock, desk.connection:
            desk.connection.execute("DELETE FROM refund_claims WHERE ticket_id=?", (ticket_id,))
        raise
    with desk._lock, desk.connection:
        if result.get("ok"):
            desk.connection.execute(
                "UPDATE tickets SET status='resolved',updated_at=? WHERE ticket_id=?",
                (datetime.now(timezone.utc).isoformat(), ticket_id),
            )
        desk.connection.execute("DELETE FROM refund_claims WHERE ticket_id=?", (ticket_id,))
    if result.get("ok"):
        desk._log("ticket_updated", ticket_id=ticket_id, status="resolved", customer_id=ticket["customer_id"])
        desk._log("refund_paid", refund_id=result["refund_id"], amount=result["amount"], customer_id=ticket["customer_id"])
    return result


def reject_refund_ticket(desk: TicketDesk, ticket_id: str, reason: str) -> dict[str, Any]:
    ticket = desk.get(ticket_id)
    if not ticket or ticket["reason"] != "refund_review" or "resolved" not in MOVES[ticket["status"]]:
        return {"ok": False, "error": "Refund ticket not found."}
    if not reason.strip():
        return {"ok": False, "error": "A rejection reason is required."}
    with desk._lock, desk.connection:
        updated = desk.connection.execute(
            "UPDATE tickets SET staff_reply=?,status='resolved',updated_at=? WHERE ticket_id=? AND status=? "
            "AND NOT EXISTS (SELECT 1 FROM refund_claims WHERE ticket_id=?)",
            (_mask_ticket_text(reason)[:500], datetime.now(timezone.utc).isoformat(), ticket_id, ticket["status"], ticket_id),
        ).rowcount
    if not updated:
        return {"ok": False, "error": "Refund ticket already changed or is being processed."}
    desk._log("ticket_updated", ticket_id=ticket_id, status="resolved", customer_id=ticket["customer_id"])
    return {"ok": True}
