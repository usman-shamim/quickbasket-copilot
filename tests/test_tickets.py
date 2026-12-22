import json

from copilot.store import Store
from copilot.customer_agent import open_customer_ticket
from copilot.tickets import (
    TicketDesk,
    approve_refund_ticket,
    detect_handover,
    reject_refund_ticket,
)
from tests.fakes import FakeChatModel


def test_T1_tickets_survive_restart(tmp_path):
    db_path = tmp_path / "tickets.sqlite"
    desk = TicketDesk(str(db_path))
    created = desk.create("C-101", "not_found", "Need delivery help", language="roman_urdu", needs_human=True)

    restored = TicketDesk(str(db_path))

    saved = restored.get(created["ticket_id"])
    assert saved["customer_id"] == "C-101"
    assert saved["language"] == "roman_urdu"
    assert saved["needs_human"] is True


def test_T6a_chat_ticket_events_keep_thread_correlation(tmp_path):
    log_path = tmp_path / "tickets.jsonl"
    desk = TicketDesk(tmp_path / "tickets.sqlite", log_path=log_path)
    created = desk.create(
        "C-101", "refund_review", "Review refund", order_id="QB-1001",
        refund={"sku": "G-201", "amount": 2350, "refund_reason": "damaged"},
        thread_id="C-101:refund-chat",
    )
    desk.set_status(created["ticket_id"], "in_progress")
    paid = approve_refund_ticket(desk, Store(today="2026-12-21"), created["ticket_id"])

    assert paid["ok"] is True
    events = [json.loads(line) for line in log_path.read_text(encoding="utf-8").splitlines()]
    ticket_events = [event for event in events if event["event"] in {"ticket_created", "ticket_updated", "refund_paid"}]
    assert ticket_events
    assert all(event["thread_id"] == "C-101:refund-chat" for event in ticket_events)
    assert "refund-chat" in log_path.read_text(encoding="utf-8")


def test_T6a_staff_ticket_events_have_no_chat_thread(tmp_path):
    log_path = tmp_path / "tickets.jsonl"
    desk = TicketDesk(log_path=log_path)
    desk.create("C-101", "not_found", "Need help")

    event = json.loads(log_path.read_text(encoding="utf-8").splitlines()[0])

    assert event["event"] == "ticket_created"
    assert "thread_id" not in event


def test_T6a_existing_database_gets_triage_columns(tmp_path):
    import sqlite3

    db_path = tmp_path / "old.sqlite"
    connection = sqlite3.connect(db_path)
    connection.execute("CREATE TABLE tickets (seq INTEGER PRIMARY KEY AUTOINCREMENT, ticket_id TEXT UNIQUE NOT NULL, customer_id TEXT NOT NULL, order_id TEXT, category TEXT NOT NULL, priority TEXT NOT NULL, status TEXT NOT NULL, reason TEXT NOT NULL, summary TEXT NOT NULL, chat_summary TEXT NOT NULL, created_at TEXT NOT NULL, updated_at TEXT NOT NULL, staff_reply TEXT NOT NULL DEFAULT '', internal_note TEXT NOT NULL DEFAULT '', refund_json TEXT)")
    connection.execute("INSERT INTO tickets(ticket_id,customer_id,category,priority,status,reason,summary,chat_summary,created_at,updated_at) VALUES('T-0001','C-101','other','normal','open','not_found','Help','', 'now','now')")
    connection.commit()
    connection.close()

    saved = TicketDesk(str(db_path)).get("T-0001")

    assert saved["language"] == "english"
    assert saved["needs_human"] is False


def test_T6a_customer_handover_and_refund_tickets_keep_triage(tmp_path):
    model = FakeChatModel(structured_responses=[
        {"category": "complaint", "priority": "normal", "language": "urdu", "summary": "Need a person", "needs_human": True},
        {"category": "refund", "priority": "high", "language": "roman_urdu", "summary": "Refund review", "needs_human": True},
    ])
    desk = TicketDesk(str(tmp_path / "tickets.sqlite"))
    customers = {"C-101": {"order_ids": ["QB-1001"]}}

    handover = open_customer_ticket(model, desk, customers, "C-101", "asked_for_human", "Mujhe insan se baat karni hai")
    refund = open_customer_ticket(model, desk, customers, "C-101", "refund_review", "Refund chahiye", order_id="QB-1001", refund={"sku": "G-201", "amount": 2350, "refund_reason": "damaged"})

    handover_saved = desk.get(handover["ticket_id"])
    refund_saved = desk.get(refund["ticket_id"])
    assert (handover_saved["language"], handover_saved["needs_human"]) == ("urdu", True)
    assert (refund_saved["language"], refund_saved["needs_human"]) == ("roman_urdu", True)


def test_T6a_handover_reason_overrides_false_triage(tmp_path):
    model = FakeChatModel(structured_responses=[
        {"category": "complaint", "priority": "normal", "language": "english", "summary": "Need a person", "needs_human": False},
    ])
    desk = TicketDesk(tmp_path / "tickets.sqlite")
    ticket = open_customer_ticket(model, desk, {"C-101": {"order_ids": []}}, "C-101", "asked_for_human", "I want a person")

    assert desk.get(ticket["ticket_id"])["needs_human"] is True


def test_T6a_ticket_reason_forces_human_routing(tmp_path):
    desk = TicketDesk(tmp_path / "tickets.sqlite")

    for reason in ("asked_for_human", "safety", "legal", "refund_review", "chat_flagged", "not_found", "tool_error"):
        ticket = desk.create("C-101", reason, f"Need help: {reason}", needs_human=False)
        assert desk.get(ticket["ticket_id"])["needs_human"] is True


def test_T3_status_moves_are_enforced(tmp_path):
    desk = TicketDesk(str(tmp_path / "tickets.sqlite"))
    ticket = desk.create("C-101", "not_found", "Need help")

    assert desk.set_status(ticket["ticket_id"], "in_progress")["ok"] is True
    assert desk.set_status(ticket["ticket_id"], "closed")["ok"] is False


def test_T7_duplicate_open_ticket_is_reused(tmp_path):
    desk = TicketDesk(str(tmp_path / "tickets.sqlite"))
    first = desk.create("C-101", "not_found", "First question", order_id="QB-1001")
    second = desk.create("C-101", "not_found", "Follow-up", order_id="QB-1001")

    assert second["ticket_id"] == first["ticket_id"]
    assert second["existing"] is True
    assert "Follow-up" in desk.get(first["ticket_id"])["internal_note"]


def test_T10_customer_projection_hides_internal_note(tmp_path):
    desk = TicketDesk(str(tmp_path / "tickets.sqlite"))
    ticket = desk.create("C-101", "not_found", "Help please", chat_summary="phone 03001234567")
    desk.add_note(ticket["ticket_id"], "private staff note")

    visible = desk.for_customer("C-101")[0]

    assert set(visible) == {"ticket_id", "status", "summary", "order_id", "staff_reply"}
    assert "private staff note" not in str(visible)


def test_T11_reply_waits_on_customer(tmp_path):
    desk = TicketDesk(str(tmp_path / "tickets.sqlite"))
    ticket = desk.create("C-101", "not_found", "Help please")

    result = desk.reply(ticket["ticket_id"], "We are checking.")

    assert result["ok"] is True
    saved = desk.get(ticket["ticket_id"])
    assert saved["status"] == "waiting_on_customer"
    assert saved["staff_reply"] == "We are checking."


def test_T4_T5_handover_detection_priority():
    assert detect_handover("I smell SMOKE") == "safety"
    assert detect_handover("I will call my lawyer") == "legal"
    assert detect_handover("Can I talk   to someone?") == "asked_for_human"
    assert detect_handover("Where is my order?") is None


def test_T4_ticket_priority_cannot_be_lowered(tmp_path):
    desk = TicketDesk(str(tmp_path / "tickets.sqlite"))

    ticket = desk.create("C-101", "safety", "Product caused a shock", priority="low")

    assert desk.get(ticket["ticket_id"])["priority"] == "urgent"


def test_T8_refund_claim_raises_existing_ticket_priority(tmp_path):
    desk = TicketDesk(tmp_path / "desk.db")
    existing = desk.create("C-101", "asked_for_human", "Please call", order_id="QB-1001")

    desk.create(
        "C-101", "refund_review", "Review item", order_id="QB-1001",
        refund={"sku": "G-201", "amount": 2350, "refund_reason": "damaged"},
    )

    saved = desk.get(existing["ticket_id"])
    assert saved["reason"] == "refund_review"
    assert saved["priority"] == "high"


def test_T8_refund_claim_preserves_urgent_priority(tmp_path):
    desk = TicketDesk(tmp_path / "desk.db")
    existing = desk.create("C-101", "safety", "Smoke", order_id="QB-1001")

    desk.create(
        "C-101", "refund_review", "Review item", order_id="QB-1001",
        refund={"sku": "G-201", "amount": 2350, "refund_reason": "damaged"},
    )

    assert desk.get(existing["ticket_id"])["priority"] == "urgent"


def test_T8_multiple_refund_claims_on_one_order_ticket_are_individual(tmp_path):
    desk = TicketDesk(tmp_path / "desk.db")
    store = Store(today="2026-12-21")
    first = desk.create("C-101", "refund_review", "Review milk", order_id="QB-1001",
                        refund={"sku": "F-102", "amount": 520, "refund_reason": "damaged"})
    second = desk.create("C-101", "refund_review", "Review rice", order_id="QB-1001",
                         refund={"sku": "G-201", "amount": 2350, "refund_reason": "damaged"})

    saved = desk.get(first["ticket_id"])
    assert second["ticket_id"] == first["ticket_id"]
    assert {claim["sku"] for claim in saved["refunds"]} == {"F-102", "G-201"}
    assert approve_refund_ticket(desk, store, first["ticket_id"], first["claim_id"])["ok"]
    assert desk.get(first["ticket_id"])["status"] == "open"
    assert approve_refund_ticket(desk, store, second["ticket_id"], second["claim_id"])["ok"]
    assert desk.get(first["ticket_id"])["status"] == "resolved"


def test_T6a_legacy_refund_marker_is_not_pending_after_restart(tmp_path):
    import sqlite3

    db_path = tmp_path / "legacy.sqlite"
    connection = sqlite3.connect(db_path)
    connection.execute("CREATE TABLE tickets (seq INTEGER PRIMARY KEY AUTOINCREMENT, ticket_id TEXT UNIQUE NOT NULL, customer_id TEXT NOT NULL, order_id TEXT, category TEXT NOT NULL, priority TEXT NOT NULL, status TEXT NOT NULL, reason TEXT NOT NULL, summary TEXT NOT NULL, chat_summary TEXT NOT NULL, created_at TEXT NOT NULL, updated_at TEXT NOT NULL, staff_reply TEXT NOT NULL DEFAULT '', internal_note TEXT NOT NULL DEFAULT '', refund_json TEXT)")
    connection.execute("CREATE TABLE refund_claims (ticket_id TEXT PRIMARY KEY)")
    connection.execute("INSERT INTO tickets(ticket_id,customer_id,order_id,category,priority,status,reason,summary,chat_summary,created_at,updated_at,refund_json) VALUES('T-0001','C-101','QB-1001','refund','high','open','refund_review','Refund','', 'now','now',?)", (json.dumps({"sku": "F-102", "amount": 520, "refund_reason": "damaged"}),))
    connection.execute("INSERT INTO refund_claims(ticket_id) VALUES('T-0001')")
    connection.commit()
    connection.close()

    desk = TicketDesk(db_path)
    saved = desk.get("T-0001")

    assert saved["refunds"][0]["status"] == "processing"
    assert approve_refund_ticket(desk, Store(today="2026-12-21"), "T-0001")["ok"] is False
    assert Store(db_path=tmp_path / "store.sqlite").list_refunds() == []


def test_T11_refund_approval_rechecks_store_rules(tmp_path):
    desk = TicketDesk(str(tmp_path / "tickets.sqlite"))
    store = Store(today="2026-12-21")
    created = desk.create(
        "C-101",
        "refund_review",
        "Review refund request",
        order_id="QB-1001",
        refund={"sku": "F-102", "amount": 520, "refund_reason": "damaged"},
    )
    store.issue_refund("QB-1001", "F-102", "damaged")

    result = approve_refund_ticket(desk, store, created["ticket_id"])

    assert result["ok"] is False
    assert "already refunded" in result["error"]
    assert desk.get(created["ticket_id"])["status"] == "open"


def test_T8_shared_database_prevents_refunds_twice(tmp_path):
    path = tmp_path / "shared.db"
    first = Store(today="2026-12-21", db_path=path)
    second = Store(today="2026-12-21", db_path=path)

    assert first.request_customer_refund("QB-1001", "F-102", "damaged")["result"] == "paid"
    assert second.request_customer_refund("QB-1001", "F-102", "damaged")["result"] == "refused"
    assert len(second.list_refunds()) == 1
    assert first.request_customer_refund("QB-1001", "G-201", "damaged") == {"result": "review", "amount": 2350}


def test_T11_rejected_refund_cannot_be_paid(tmp_path):
    desk = TicketDesk(tmp_path / "desk.db")
    store = Store(today="2026-12-21")
    created = desk.create("C-101", "refund_review", "Review", order_id="QB-1001",
                          refund={"sku": "G-201", "amount": 2350, "refund_reason": "damaged"})

    assert reject_refund_ticket(desk, created["ticket_id"], "Request rejected")["ok"]
    assert not approve_refund_ticket(desk, store, created["ticket_id"])["ok"]
    assert store.list_refunds() == []


def test_T2_summary_masks_personal_data(tmp_path):
    desk = TicketDesk(tmp_path / "desk.db")
    ticket = desk.create("C-101", "asked_for_human", "Call me at 0300-1234567")
    assert desk.get(ticket["ticket_id"])["summary"] == "Call me at [PHONE]"


def test_T7_escalation_preserves_ticket_and_raises_priority(tmp_path):
    desk = TicketDesk(tmp_path / "desk.db")
    first = desk.create("C-101", "asked_for_human", "Please call", order_id="QB-1001")
    urgent = desk.create("C-101", "safety", "Smoke from kettle", order_id="qb 1001")

    assert urgent["ticket_id"] == first["ticket_id"]
    assert desk.open_tickets()[0]["priority"] == "urgent"
    assert desk.for_customer("C-102") == []
