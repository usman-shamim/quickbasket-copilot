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
                customer_id TEXT NOT NULL, thread_id TEXT, order_id TEXT, category TEXT NOT NULL,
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
        if "thread_id" not in columns:
            self.connection.execute("ALTER TABLE tickets ADD COLUMN thread_id TEXT")
        claim_columns = {
            row[1] for row in self.connection.execute("PRAGMA table_info(refund_claims)")
        }
        if claim_columns and "claim_id" not in claim_columns:
            self.connection.execute("ALTER TABLE refund_claims RENAME TO refund_claims_legacy")
        self.connection.execute(
            """CREATE TABLE IF NOT EXISTS refund_claims (
                claim_id INTEGER PRIMARY KEY AUTOINCREMENT, ticket_id TEXT NOT NULL,
                sku TEXT NOT NULL, amount INTEGER NOT NULL, refund_reason TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'pending', staff_reason TEXT NOT NULL DEFAULT '',
                refund_id TEXT, created_at TEXT NOT NULL, updated_at TEXT NOT NULL,
                UNIQUE(ticket_id, sku, refund_reason)
            )"""
        )
        self._migrate_refund_claims()
        self.connection.commit()

    def _migrate_refund_claims(self) -> None:
        legacy_ids: set[str] = set()
        if self.connection.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table' AND name='refund_claims_legacy'"
        ).fetchone():
            legacy_ids = {
                row[0] for row in self.connection.execute("SELECT ticket_id FROM refund_claims_legacy")
            }
        rows = self.connection.execute(
            "SELECT ticket_id, refund_json FROM tickets WHERE refund_json IS NOT NULL"
        ).fetchall()
        now = datetime.now(timezone.utc).isoformat()
        for row in rows:
            try:
                refund = json.loads(row["refund_json"])
            except (TypeError, ValueError):
                continue
            if not isinstance(refund, dict) or not {"sku", "amount", "refund_reason"} <= refund.keys():
                continue
            status = "processing" if row["ticket_id"] in legacy_ids else "pending"
            self.connection.execute(
                "INSERT OR IGNORE INTO refund_claims(ticket_id,sku,amount,refund_reason,status,created_at,updated_at) VALUES(?,?,?,?,?,?,?)",
                (row["ticket_id"], refund["sku"], refund["amount"], refund["refund_reason"], status, now, now),
            )

    def _log(self, event: str, **fields: Any) -> None:
        if self.log_path:
            log_event(self.log_path, event, **fields)

    def create(self, customer_id: str, reason: str, summary: str, category: str = "other", priority: str | None = None, order_id: str | None = None, chat_summary: str = "", refund: dict[str, Any] | None = None, language: str = "english", needs_human: bool = False, thread_id: str | None = None) -> dict[str, Any]:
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
        needs_human = needs_human or reason in {
            "asked_for_human", "safety", "legal", "refund_review", "chat_flagged", "not_found", "tool_error",
        }
        with self._lock, self.connection:
            self.connection.execute("BEGIN IMMEDIATE")
            result = self._create(customer_id, reason, cleaned, category, priority, order_id, chat_summary, refund, language, needs_human, thread_id)
        saved_thread_id = self.connection.execute(
            "SELECT thread_id FROM tickets WHERE ticket_id=?", (result["ticket_id"],)
        ).fetchone()[0]
        event = "ticket_updated" if result["existing"] else "ticket_created"
        self._log(event, customer_id=customer_id, ticket_id=result["ticket_id"], reason=reason,
                  status=result["status"], priority=priority, thread_id=saved_thread_id)
        return result

    def _create(self, customer_id: str, reason: str, cleaned: str, category: str, priority: str,
                order_id: str | None, chat_summary: str, refund: dict[str, Any] | None,
                language: str, needs_human: bool, thread_id: str | None) -> dict[str, Any]:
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
                "UPDATE tickets SET internal_note=?, updated_at=?, priority=?, language=?, needs_human=?, thread_id=COALESCE(thread_id, ?) WHERE ticket_id=?",
                (note[:5000], now, elevated, language, int(needs_human or row["needs_human"]), thread_id, row["ticket_id"]),
            )
            claim_id = self._add_refund_claim(row["ticket_id"], refund, now) if refund else None
            return {"ok": True, "ticket_id": row["ticket_id"], "status": row["status"], "existing": True, **({"claim_id": claim_id} if claim_id else {})}
        seq = self.connection.execute("SELECT COALESCE(MAX(seq),0)+1 FROM tickets").fetchone()[0]
        ticket_id = f"T-{seq:04d}"
        self.connection.execute(
            "INSERT INTO tickets(ticket_id,customer_id,thread_id,order_id,category,priority,status,reason,summary,chat_summary,language,needs_human,created_at,updated_at,refund_json) VALUES(?,?,?,?,?,?,'open',?,?,?,?,?,?,?,?)",
            (ticket_id, customer_id, thread_id, order_id, category, priority, reason, cleaned, _mask_ticket_text(chat_summary)[:500], language, int(needs_human), now, now, json.dumps(refund) if refund else None),
        )
        claim_id = self._add_refund_claim(ticket_id, refund, now) if refund else None
        return {"ok": True, "ticket_id": ticket_id, "status": "open", "existing": False, **({"claim_id": claim_id} if claim_id else {})}

    def _add_refund_claim(self, ticket_id: str, refund: dict[str, Any], now: str) -> int:
        self.connection.execute(
            "UPDATE tickets SET reason='refund_review', category='refund', "
            "priority=CASE WHEN priority IN ('low','normal') THEN 'high' ELSE priority END, "
            "refund_json=COALESCE(refund_json, ?) WHERE ticket_id=?",
            (json.dumps(refund), ticket_id),
        )
        self.connection.execute(
            "INSERT OR IGNORE INTO refund_claims(ticket_id,sku,amount,refund_reason,created_at,updated_at) VALUES(?,?,?,?,?,?)",
            (ticket_id, refund["sku"], refund["amount"], refund["refund_reason"], now, now),
        )
        row = self.connection.execute(
            "SELECT claim_id FROM refund_claims WHERE ticket_id=? AND sku=? AND refund_reason=?",
            (ticket_id, refund["sku"], refund["refund_reason"]),
        ).fetchone()
        return int(row["claim_id"])

    def _dict(self, row: sqlite3.Row) -> dict[str, Any]:
        item = dict(row)
        raw = item.pop("refund_json")
        legacy = json.loads(raw) if raw else None
        claims = self.connection.execute(
            "SELECT claim_id,sku,amount,refund_reason,status,staff_reason,refund_id FROM refund_claims WHERE ticket_id=? ORDER BY claim_id",
            (item["ticket_id"],),
        ).fetchall()
        item["refunds"] = [dict(claim) for claim in claims]
        item["refund"] = item["refunds"][0] if item["refunds"] else legacy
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
                "AND NOT EXISTS (SELECT 1 FROM refund_claims WHERE ticket_id=? AND status='processing')",
                (status, datetime.now(timezone.utc).isoformat(), ticket_id, ticket["status"], ticket_id),
            ).rowcount
        if not updated:
            return {"ok": False, "error": "Ticket changed before the update."}
        self._log("ticket_updated", ticket_id=ticket_id, status=status, customer_id=ticket["customer_id"], thread_id=ticket.get("thread_id"))
        return {"ok": True}

    def reply(self, ticket_id: str, text: str) -> dict[str, Any]:
        ticket = self.get(ticket_id)
        if not ticket or (ticket["status"] != "waiting_on_customer" and "waiting_on_customer" not in MOVES[ticket["status"]]):
            return {"ok": False, "error": "Ticket cannot receive a staff reply in its current state."}
        with self._lock, self.connection:
            updated = self.connection.execute(
                "UPDATE tickets SET staff_reply=?,status='waiting_on_customer',updated_at=? "
                "WHERE ticket_id=? AND status=? AND NOT EXISTS (SELECT 1 FROM refund_claims WHERE ticket_id=? AND status='processing')",
                (_mask_ticket_text(text)[:500], datetime.now(timezone.utc).isoformat(), ticket_id, ticket["status"], ticket_id),
            ).rowcount
        if not updated:
            return {"ok": False, "error": "Ticket changed before the reply."}
        self._log("ticket_updated", ticket_id=ticket_id, status="waiting_on_customer", customer_id=ticket["customer_id"], thread_id=ticket.get("thread_id"))
        return {"ok": True}

    def add_note(self, ticket_id: str, text: str) -> dict[str, Any]:
        ticket = self.get(ticket_id)
        if not ticket:
            return {"ok": False, "error": "Ticket not found."}
        note = (ticket["internal_note"] + "\n" + _mask_ticket_text(text)).strip()
        self.connection.execute("UPDATE tickets SET internal_note=?,updated_at=? WHERE ticket_id=?", (note[:5000], datetime.now(timezone.utc).isoformat(), ticket_id))
        self.connection.commit()
        return {"ok": True}


def _pending_claim(desk: TicketDesk, ticket_id: str, claim_id: int | None) -> sqlite3.Row | None:
    if claim_id is not None:
        return desk.connection.execute(
            "SELECT * FROM refund_claims WHERE ticket_id=? AND claim_id=? AND status='pending'",
            (ticket_id, claim_id),
        ).fetchone()
    rows = desk.connection.execute(
        "SELECT * FROM refund_claims WHERE ticket_id=? AND status='pending' ORDER BY claim_id",
        (ticket_id,),
    ).fetchall()
    return rows[0] if len(rows) == 1 else None


def approve_refund_ticket(
    desk: TicketDesk, store: Store, ticket_id: str, claim_id: int | None = None,
) -> dict[str, Any]:
    ticket = desk.get(ticket_id)
    if not ticket or ticket["reason"] != "refund_review" or "resolved" not in MOVES[ticket["status"]]:
        return {"ok": False, "error": "Refund ticket not found."}
    with desk._lock, desk.connection:
        claim = _pending_claim(desk, ticket_id, claim_id)
        if claim is None:
            return {"ok": False, "error": "A unique pending refund claim is required."}
        claimed = desk.connection.execute(
            "UPDATE refund_claims SET status='processing',updated_at=? WHERE claim_id=? AND status='pending'",
            (datetime.now(timezone.utc).isoformat(), claim["claim_id"]),
        ).rowcount
    if not claimed:
        return {"ok": False, "error": "Refund claim already changed or is being processed."}
    try:
        result = store.issue_refund(ticket["order_id"], claim["sku"], claim["refund_reason"])
    except Exception:
        with desk._lock, desk.connection:
            desk.connection.execute(
                "UPDATE refund_claims SET status='pending',updated_at=? WHERE claim_id=? AND status='processing'",
                (datetime.now(timezone.utc).isoformat(), claim["claim_id"]),
            )
        raise
    now = datetime.now(timezone.utc).isoformat()
    with desk._lock, desk.connection:
        if result.get("ok"):
            desk.connection.execute(
                "UPDATE refund_claims SET status='paid',refund_id=?,updated_at=? WHERE claim_id=?",
                (result["refund_id"], now, claim["claim_id"]),
            )
            pending = desk.connection.execute(
                "SELECT 1 FROM refund_claims WHERE ticket_id=? AND status IN ('pending','processing') LIMIT 1",
                (ticket_id,),
            ).fetchone()
            if pending is None:
                desk.connection.execute(
                    "UPDATE tickets SET status='resolved',updated_at=? WHERE ticket_id=?",
                    (now, ticket_id),
                )
        else:
            desk.connection.execute(
                "UPDATE refund_claims SET status='rejected',staff_reason=?,updated_at=? WHERE claim_id=?",
                (result.get("error", "Refund was not eligible."), now, claim["claim_id"]),
            )
    result = {**result, "claim_id": claim["claim_id"]}
    if result.get("ok"):
        status = desk.get(ticket_id)["status"]
        desk._log("ticket_updated", ticket_id=ticket_id, status=status, customer_id=ticket["customer_id"], thread_id=ticket.get("thread_id"))
        desk._log("refund_paid", refund_id=result["refund_id"], amount=result["amount"], customer_id=ticket["customer_id"], thread_id=ticket.get("thread_id"))
    return result


def reject_refund_ticket(
    desk: TicketDesk, ticket_id: str, reason: str, claim_id: int | None = None,
) -> dict[str, Any]:
    ticket = desk.get(ticket_id)
    if not ticket or ticket["reason"] != "refund_review" or "resolved" not in MOVES[ticket["status"]]:
        return {"ok": False, "error": "Refund ticket not found."}
    if not reason.strip():
        return {"ok": False, "error": "A rejection reason is required."}
    with desk._lock, desk.connection:
        claim = _pending_claim(desk, ticket_id, claim_id)
        if claim is None:
            return {"ok": False, "error": "A unique pending refund claim is required."}
        now = datetime.now(timezone.utc).isoformat()
        updated = desk.connection.execute(
            "UPDATE refund_claims SET status='rejected',staff_reason=?,updated_at=? WHERE claim_id=? AND status='pending'",
            (_mask_ticket_text(reason)[:500], now, claim["claim_id"]),
        ).rowcount
        if not updated:
            return {"ok": False, "error": "Refund claim already changed or is being processed."}
        pending = desk.connection.execute(
            "SELECT 1 FROM refund_claims WHERE ticket_id=? AND status IN ('pending','processing') LIMIT 1",
            (ticket_id,),
        ).fetchone()
        status = "resolved" if pending is None else ticket["status"]
        desk.connection.execute(
            "UPDATE tickets SET staff_reply=?,status=?,updated_at=? WHERE ticket_id=? AND status=?",
            (_mask_ticket_text(reason)[:500], status, now, ticket_id, ticket["status"]),
        )
    desk._log("ticket_updated", ticket_id=ticket_id, status=status, customer_id=ticket["customer_id"], thread_id=ticket.get("thread_id"))
    return {"ok": True, "claim_id": claim["claim_id"]}
