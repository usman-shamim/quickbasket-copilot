"""Store and privacy tests for R1 to R18."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from threading import Event, Lock

from copilot.safety import mask_pii
from copilot.store import Store, normalize_order_id

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
TODAY = "2026-12-21"


def make_store(today: str = TODAY) -> Store:
    return Store(data_dir=str(DATA_DIR), today=today)


def test_R1a_normalizes_qb1001():
    assert normalize_order_id("qb1001") == "QB-1001"


def test_R1b_normalizes_qb_space():
    assert normalize_order_id("QB 1001") == "QB-1001"


def test_R1c_normalizes_hash_lower():
    assert normalize_order_id("#qb-1001") == "QB-1001"
    assert normalize_order_id("  #QB-1001  ") == "QB-1001"


def test_R1d_rejects_bad_ids():
    for bad in [
        "QB-100",
        "QB-10011",
        "QB---1001",
        "QB  1001",
        "QB- 1001",
        "hello",
        "",
        "QB-ABCD",
        None,
    ]:
        assert normalize_order_id(bad) is None


def test_R2a_get_order_returns_full_order_with_items():
    order = make_store().get_order("qb 1001")
    assert order["order_id"] == "QB-1001"
    assert order["customer_name"] == "Ayesha Siddiqui"
    assert order["phone"] == "0300-*****67"
    assert order["area"] == "Gulshan-e-Iqbal"
    assert order["note"] == ""
    assert order["status"] == "delivered"
    assert order["placed_on"] == "2026-12-19"
    assert order["delivered_on"] == "2026-12-20"
    assert order["items"] == [
        {
            "sku": "F-102",
            "name": "Fresh milk (1 litre)",
            "category": "fresh",
            "qty": 2,
            "price": 260,
            "line_total": 520,
        },
        {
            "sku": "G-201",
            "name": "Basmati rice (5 kg)",
            "category": "grocery",
            "qty": 1,
            "price": 2350,
            "line_total": 2350,
        },
    ]
    assert order["delivery_fee"] == 150
    assert order["total"] == 3020


def test_R2b_unknown_order_returns_none():
    assert make_store().get_order("QB-9999") is None
    assert make_store().get_order("not an order") is None


def test_R3a_phone_is_masked_first4_last2():
    order = make_store().get_order("QB-1001")
    assert order["phone"] == "0300-*****67"
    other = make_store().get_order("QB-1002")
    assert other["phone"] == "0373-*****78"


def test_R4a_note_pii_is_masked_before_showing():
    order = make_store().get_order("QB-1018")
    assert order["note"] == "If I am not home, call my brother on [PHONE]."


def test_R4b_plain_note_unchanged():
    order = make_store().get_order("QB-1003")
    assert order["note"] == "Leave the parcel with the guard at the gate."


def test_R5a_phone_forms_masked():
    for phone in [
        "0300-1234567",
        "03001234567",
        "+92 300 1234567",
        "+923001234567",
        "0300 123 4567",
        "0300-123-4567",
    ]:
        assert mask_pii(f"Call {phone} now") == "Call [PHONE] now"


def test_R5b_cnic_masked():
    assert mask_pii("CNIC 12345-1234567-1 ok") == "CNIC [CNIC] ok"


def test_R5c_email_masked():
    assert (
        mask_pii("Write to name@example.com today")
        == "Write to [EMAIL] today"
    )
    assert (
        make_store().get_order("QB-1025")["note"]
        == "Send the bill to [EMAIL] please."
    )


def test_R5d_card_masked():
    for card in [
        "4111 1111 1111 1111",
        "4111-1111-1111-1111",
        "4111111111111111",
    ]:
        assert mask_pii(f"Card {card} end") == "Card [CARD] end"
    assert mask_pii("0300123456789012") == "[CARD]"


def test_R5e_non_pii_text_unchanged():
    text = "Order QB-1001 costs Rs 3020"
    assert mask_pii(text) == text


def test_R6a_search_by_name_part():
    results = make_store().find_products("rice")
    assert len(results) == 1
    assert results[0]["sku"] == "G-201"
    assert results[0]["name"] == "Basmati rice (5 kg)"
    assert results[0]["price"] == 2350
    assert results[0]["in_stock"] is True


def test_R6b_search_by_sku_and_name_case_insensitive():
    store = make_store()
    by_sku = store.find_products("g-201")
    by_name = store.find_products("BASMATI")
    assert [p["sku"] for p in by_sku] == ["G-201"]
    assert [p["sku"] for p in by_name] == ["G-201"]


def test_R6c_search_returns_at_most_5():
    results = make_store().find_products("F-")
    assert len(results) == 5
    assert all(
        set(p) == {"sku", "name", "category", "price", "in_stock"} for p in results
    )


def test_R6d_empty_search_returns_nothing():
    store = make_store()
    assert store.find_products("") == []
    assert store.find_products("   ") == []
    assert store.find_products("zzzz-not-a-product") == []


def test_R7a_not_delivered_order_refused():
    result = make_store().check_refund("QB-1005", "F-101", "damaged")
    assert result["eligible"] is False
    assert result["amount"] == 0


def test_R7b_cancelled_order_refused():
    result = make_store().check_refund("QB-1007", "G-204", "damaged")
    assert result["eligible"] is False
    assert result["amount"] == 0


def test_R7c_delivered_order_eligible():
    result = make_store().check_refund("QB-1001", "F-102", "damaged")
    assert result["eligible"] is True
    assert result["amount"] == 520
    assert isinstance(result["message"], str) and result["message"]


def test_R8a_sku_case_insensitive():
    result = make_store().check_refund("QB-1001", "f-102", "damaged")
    assert result["eligible"] is True
    assert result["amount"] == 520


def test_R8b_sku_missing_from_order_refused():
    result = make_store().check_refund("QB-1001", "E-401", "damaged")
    assert result["eligible"] is False
    assert result["amount"] == 0
    missing_order = make_store().check_refund("QB-9999", "F-102", "damaged")
    assert missing_order["eligible"] is False


def test_R9a_reason_normalized():
    store = make_store()
    assert store.check_refund("QB-1001", "F-102", "Wrong item")["eligible"] is True
    assert store.check_refund("QB-1001", "F-102", "wrong-item")["eligible"] is True
    assert store.check_refund("QB-1001", "F-102", "DAMAGED")["amount"] == 520


def test_R9b_unknown_reason_refused():
    result = make_store().check_refund("QB-1001", "F-102", "broken")
    assert result["eligible"] is False
    assert result["amount"] == 0


def test_R10_category_reason_table():
    store = make_store()
    # fresh: expired allowed, not_working and changed_mind refused
    assert store.check_refund("QB-1001", "F-102", "expired")["eligible"] is True
    assert store.check_refund("QB-1011", "F-106", "not_working")["eligible"] is False
    assert store.check_refund("QB-1001", "F-102", "changed_mind")["eligible"] is False
    # grocery: expired and changed_mind allowed
    assert store.check_refund("QB-1009", "G-204", "expired")["eligible"] is True
    assert store.check_refund("QB-1009", "G-204", "changed_mind")["amount"] == 1650
    # household: changed_mind allowed, expired and not_working refused
    assert store.check_refund("QB-1018", "H-303", "changed_mind")["eligible"] is True
    assert store.check_refund("QB-1018", "H-303", "expired")["eligible"] is False
    assert store.check_refund("QB-1018", "H-303", "not_working")["eligible"] is False
    # electronics: not_working allowed, expired and changed_mind refused
    assert store.check_refund("QB-1003", "E-401", "not_working")["amount"] == 6500
    assert store.check_refund("QB-1003", "E-401", "expired")["eligible"] is False
    assert store.check_refund("QB-1003", "E-401", "changed_mind")["eligible"] is False


def test_R11a_fresh_day_1_is_ok():
    result = make_store("2026-12-21").check_refund("QB-1001", "F-102", "damaged")
    assert result["eligible"] is True


def test_R11b_fresh_day_2_is_too_late():
    result = make_store("2026-12-22").check_refund("QB-1001", "F-102", "damaged")
    assert result["eligible"] is False
    assert result["amount"] == 0


def test_R11c_non_fresh_day_7_is_ok():
    result = make_store("2026-12-21").check_refund("QB-1003", "E-401", "damaged")
    assert result["eligible"] is True
    assert result["amount"] == 6500


def test_R11d_non_fresh_day_8_is_too_late():
    result = make_store("2026-12-22").check_refund("QB-1003", "E-401", "damaged")
    assert result["eligible"] is False
    assert result["amount"] == 0


def test_R12a_amount_is_qty_times_price():
    result = make_store().check_refund("QB-1001", "F-102", "damaged")
    assert result["amount"] == 2 * 260


def test_R12b_delivery_fee_not_refunded():
    result = make_store().check_refund("QB-1001", "F-102", "damaged")
    assert result["amount"] == 520
    assert result["amount"] != 520 + 150


def test_R13_line_refunded_only_once():
    store = make_store()
    first = store.issue_refund("QB-1001", "F-102", "damaged")
    assert first["ok"] is True
    again = store.check_refund("QB-1001", "F-102", "damaged")
    assert again["eligible"] is False
    second = store.issue_refund("QB-1001", "F-102", "damaged")
    assert second["ok"] is False
    assert len(store.list_refunds()) == 1


def test_R13_concurrent_issue_refunds_reject_the_second_attempt(monkeypatch):
    store = make_store()
    original_check_refund = store.check_refund
    first_check_complete = Event()
    second_check_started = Event()
    call_lock = Lock()
    check_calls = 0

    def pause_first_check(order_id, sku, reason):
        nonlocal check_calls
        result = original_check_refund(order_id, sku, reason)
        with call_lock:
            check_calls += 1
            call_number = check_calls
        if call_number == 1:
            first_check_complete.set()
            second_check_started.wait(timeout=1)
        else:
            second_check_started.set()
        return result

    monkeypatch.setattr(store, "check_refund", pause_first_check)
    with ThreadPoolExecutor(max_workers=2) as executor:
        first = executor.submit(store.issue_refund, "QB-1001", "F-102", "damaged")
        assert first_check_complete.wait(timeout=1)
        second = executor.submit(store.issue_refund, "QB-1001", "F-102", "damaged")
        first_result = first.result(timeout=3)
        second_result = second.result(timeout=3)

    assert sum(result["ok"] for result in (first_result, second_result)) == 1
    assert len(store.list_refunds()) == 1


def test_R14a_issue_returns_id_amount_and_saves_refund():
    store = make_store()
    result = store.issue_refund("QB-1001", "F-102", "damaged")
    assert result == {"ok": True, "refund_id": "RF-0001", "amount": 520}
    assert store.list_refunds() == [
        {
            "refund_id": "RF-0001",
            "order_id": "QB-1001",
            "sku": "F-102",
            "reason": "damaged",
            "amount": 520,
        }
    ]


def test_R14b_refusal_uses_no_number():
    store = make_store()
    refused = store.issue_refund("QB-1005", "F-101", "damaged")
    assert refused["ok"] is False and isinstance(refused["error"], str)
    ok = store.issue_refund("QB-1001", "F-102", "damaged")
    assert ok["ok"] is True
    assert ok["refund_id"] == "RF-0001"


def test_R14c_issue_rechecks_rules_without_check_first():
    store = make_store()
    for order_id, sku, reason in [
        ("QB-1005", "F-101", "damaged"),
        ("QB-1003", "E-401", "changed_mind"),
        ("QB-1001", "E-401", "damaged"),
        ("QB-1001", "F-102", "broken"),
        ("QB-9999", "F-102", "damaged"),
    ]:
        result = store.issue_refund(order_id, sku, reason)
        assert result["ok"] is False
        assert isinstance(result["error"], str)
    assert store.list_refunds() == []


def test_R14d_refund_numbers_sequential():
    store = make_store()
    first = store.issue_refund("QB-1001", "F-102", "damaged")
    second = store.issue_refund("QB-1021", "G-205", "damaged")
    assert first["refund_id"] == "RF-0001"
    assert second["refund_id"] == "RF-0002"
    assert second["amount"] == 3 * 380


def test_R15a_ticket_summary_length_limits():
    store = make_store()
    assert store.create_ticket("", "other", "low")["ok"] is False
    assert store.create_ticket("a" * 201, "other", "low")["ok"] is False
    assert store.create_ticket("a", "other", "low")["ok"] is True
    assert store.create_ticket("a" * 200, "other", "low")["ok"] is True


def test_R15d_ticket_summary_masks_pii():
    store = make_store()
    assert store.create_ticket(
        "Phone 0300-1234567, CNIC 12345-1234567-1",
        "other",
        "low",
    )["ok"] is True
    ticket = store.list_tickets()[0]
    assert ticket["summary"] == "Phone [PHONE], CNIC [CNIC]"
    assert "0300-1234567" not in ticket["summary"]
    assert "12345-1234567-1" not in ticket["summary"]


def test_R15b_ticket_unknown_order_refused_and_optional_order_works():
    store = make_store()
    bad = store.create_ticket("Problem", "refund", "normal", "QB-9999")
    assert bad["ok"] is False
    bad_form = store.create_ticket("Problem", "refund", "normal", "nonsense")
    assert bad_form["ok"] is False
    no_order = store.create_ticket("Problem", "refund", "normal")
    assert no_order["ok"] is True
    with_order = store.create_ticket("Problem", "refund", "normal", "qb 1001")
    assert with_order["ok"] is True
    assert store.list_tickets()[0]["order_id"] is None
    assert store.list_tickets()[1]["order_id"] == "QB-1001"


def test_R15c_bad_category_or_priority_refused():
    store = make_store()
    assert store.create_ticket("Problem", "complaints", "normal")["ok"] is False
    assert store.create_ticket("Problem", "other", "critical")["ok"] is False


def test_R16a_all_categories_and_priorities_accepted():
    store = make_store()
    categories = [
        "order_status",
        "refund",
        "delivery_problem",
        "product_question",
        "complaint",
        "other",
    ]
    priorities = ["low", "normal", "high", "urgent"]
    for index, category in enumerate(categories):
        priority = priorities[index % len(priorities)]
        result = store.create_ticket(f"Ticket {category}", category, priority)
        assert result["ok"] is True
    assert len(store.list_tickets()) == len(categories)


def test_R17a_ticket_numbers_sequential_and_refused_uses_no_number():
    store = make_store()
    first = store.create_ticket("First", "other", "low")
    refused = store.create_ticket("", "other", "low")
    second = store.create_ticket("Second", "other", "low")
    assert first == {"ok": True, "ticket_id": "T-0001"}
    assert refused["ok"] is False
    assert second == {"ok": True, "ticket_id": "T-0002"}


def test_R18a_stores_do_not_share_tickets_or_refunds():
    store_a = make_store()
    store_b = make_store()
    store_a.issue_refund("QB-1001", "F-102", "damaged")
    store_a.create_ticket("Only in A", "other", "low")
    assert store_b.list_tickets() == []
    assert store_b.list_refunds() == []
    first_b_ticket = store_b.create_ticket("In B", "other", "low")
    first_b_refund = store_b.issue_refund("QB-1001", "F-102", "damaged")
    assert first_b_ticket["ticket_id"] == "T-0001"
    assert first_b_refund["refund_id"] == "RF-0001"
    assert len(store_a.list_tickets()) == 1
    assert len(store_a.list_refunds()) == 1
