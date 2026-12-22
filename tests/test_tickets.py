from copilot.store import Store
from copilot.tickets import (
    TicketDesk,
    approve_refund_ticket,
    detect_handover,
    reject_refund_ticket,
)


def test_T1_tickets_survive_restart(tmp_path):
    db_path = tmp_path / "tickets.sqlite"
    desk = TicketDesk(str(db_path))
    created = desk.create("C-101", "not_found", "Need delivery help")

    restored = TicketDesk(str(db_path))

    assert restored.get(created["ticket_id"])["customer_id"] == "C-101"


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
