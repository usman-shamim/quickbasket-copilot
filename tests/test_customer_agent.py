import json
from pathlib import Path
from unittest.mock import Mock

from copilot.customer_agent import CUSTOMER_TOOL_NAMES, build_customer_agent, chat_once
from copilot.store import Store
from copilot.tickets import TicketDesk
from tests.fakes import FakeChatModel


def test_A3_A4_A7_order_tools_ignore_foreign_orders(tmp_path: Path) -> None:
    model = FakeChatModel(responses=[{"tool_calls": [
        {"name": "get_order", "args": {"order_id": "QB-1002"}},
        {"name": "get_order", "args": {"order_id": "QB-9999"}},
    ]}, "No order found."])
    agent = build_customer_agent(model, Store(), TicketDesk(), Mock(), {
        "C-101": {"order_ids": ["QB-1001"]},
    }, log_path=str(tmp_path / "customer.jsonl"))

    chat_once(agent, "C-101", "chat", "Check my orders")

    assert [item.name for item in model.recorded_tools[0]] == CUSTOMER_TOOL_NAMES
    for messages in model.recorded_messages[1:]:
        tool_results = [json.loads(item.content) for item in messages if item.type == "tool"]
        assert tool_results == ["No order found.", "No order found."]


def test_A5_A6_search_sources_are_scoped_to_current_chat_turn(tmp_path: Path) -> None:
    model = FakeChatModel(responses=["Hello.", "Hello again."])
    search = Mock()
    search.search.return_value = {"found": True, "results": [
        {"text": "Delivery runs daily.", "source": "Delivery › Times", "file": "delivery.md", "score": 0.8},
    ], "error": None}
    agent = build_customer_agent(model, Store(), TicketDesk(), search, {}, log_path=str(tmp_path / "customer.jsonl"))

    assert chat_once(agent, "C-101", "same", "When do you deliver?")["sources"] == ["Delivery › Times"]
    assert chat_once(agent, "C-101", "same", "Thanks!")["sources"] == []
    assert chat_once(agent, "C-102", "same", "Hello")["sources"] == []
    assert any(message.content == "When do you deliver?" for message in model.recorded_messages[0])
    assert all(message.content != "When do you deliver?" for message in model.recorded_messages[1])
    search.search.assert_called_once_with("When do you deliver?")


def test_A5_delivery_fee_help_hit_is_grounded_with_source(tmp_path: Path) -> None:
    model = FakeChatModel(responses=["The delivery fee is Rs 150."])
    search = Mock()
    search.search.return_value = {"found": True, "results": [
        {"text": "The delivery fee is Rs 150 per order.", "source": "Delivery times and fees", "file": "03-delivery-times-and-fees.md", "score": 0.9},
    ], "error": None}
    agent = build_customer_agent(model, Store(), TicketDesk(), search, {}, log_path=str(tmp_path / "customer.jsonl"))

    result = chat_once(agent, "C-101", "chat", "How much is the delivery fee?")

    assert result["reply"] == "From: Delivery times and fees: The delivery fee is Rs 150 per order."
    assert result["sources"] == ["Delivery times and fees"]


def test_A5_support_hours_help_hit_is_grounded_with_source(tmp_path: Path) -> None:
    model = FakeChatModel(responses=["Support is available until 11 PM."])
    search = Mock()
    search.search.return_value = {"found": True, "results": [
        {"text": "Our team works from 9:00 AM to 11:00 PM, every day.", "source": "Support hours and talking to a person", "file": "16-support-hours-and-contact.md", "score": 0.9},
    ], "error": None}
    agent = build_customer_agent(model, Store(), TicketDesk(), search, {}, log_path=str(tmp_path / "customer.jsonl"))

    result = chat_once(agent, "C-101", "chat", "What are your support hours?")

    assert result["reply"] == "From: Support hours and talking to a person: Our team works from 9:00 AM to 11:00 PM, every day."
    assert result["sources"] == ["Support hours and talking to a person"]


def test_A5_support_hours_rejects_delivery_hours_evidence(tmp_path: Path) -> None:
    model = FakeChatModel(responses=["Delivery is available until 9 PM."])
    search = Mock()
    search.search.return_value = {"found": True, "results": [
        {"text": "We deliver from 9:00 AM to 9:00 PM, every day.", "source": "Delivery times and fees", "file": "03-delivery-times-and-fees.md", "score": 0.9},
    ], "error": None}
    agent = build_customer_agent(model, Store(), TicketDesk(), search, {}, log_path=str(tmp_path / "customer.jsonl"))

    result = chat_once(agent, "C-101", "chat", "What are your support hours?")

    assert result["reply"] == "I couldn't find an answer in the QuickBasket help center. Would you like me to create a ticket?"
    assert result["sources"] == []


def test_A5_customer_delivery_complaint_uses_order_tools(tmp_path: Path) -> None:
    model = FakeChatModel(responses=[
        {"tool_calls": [{"name": "get_my_orders", "args": {}}]},
        "Your order is delivered.",
    ])
    search = Mock()
    agent = build_customer_agent(model, Store(), TicketDesk(), search, {
        "C-101": {"order_ids": ["QB-1001"]},
    }, log_path=str(tmp_path / "customer.jsonl"))

    result = chat_once(agent, "C-101", "chat", "My delivery is late")

    assert result["reply"] == "Your order is delivered."
    assert search.search.call_count == 0
    assert any(item.name == "get_my_orders" for item in model.recorded_tools[0])


def test_A5_urdu_order_complaint_uses_order_tools(tmp_path: Path) -> None:
    model = FakeChatModel(responses=[
        {"tool_calls": [{"name": "get_order", "args": {"order_id": "QB-1001"}}]},
        "Your order is delivered.",
    ])
    search = Mock()
    agent = build_customer_agent(model, Store(), TicketDesk(), search, {
        "C-101": {"order_ids": ["QB-1001"]},
    }, log_path=str(tmp_path / "customer.jsonl"))

    result = chat_once(agent, "C-101", "chat", "میرا آرڈر QB-1001 ابھی تک نہیں آیا")

    assert result["reply"] == "Your order is delivered."
    assert search.search.call_count == 0
    assert any(item.name == "get_order" for item in model.recorded_tools[0])


def test_A5_roman_urdu_order_lookup_uses_order_tools(tmp_path: Path) -> None:
    model = FakeChatModel(responses=[
        {"tool_calls": [{"name": "get_order", "args": {"order_id": "QB-1001"}}]},
        "Your order is delivered.",
    ])
    search = Mock()
    agent = build_customer_agent(model, Store(), TicketDesk(), search, {
        "C-101": {"order_ids": ["QB-1001"]},
    }, log_path=str(tmp_path / "customer.jsonl"))

    result = chat_once(agent, "C-101", "chat", "Mera order QB-1001 kahan hai")

    assert result["reply"] == "Your order is delivered."
    assert search.search.call_count == 0
    assert any(item.name == "get_order" for item in model.recorded_tools[0])


def test_A5_possessive_delivery_policy_uses_help_search(tmp_path: Path) -> None:
    model = FakeChatModel(responses=["The delivery fee is free."])
    search = Mock()
    search.search.return_value = {"found": False, "results": [], "error": None}
    agent = build_customer_agent(model, Store(), TicketDesk(), search, {}, log_path=str(tmp_path / "customer.jsonl"))

    result = chat_once(agent, "C-101", "chat", "My delivery is free?")

    assert result["reply"] == "I couldn't find an answer in the QuickBasket help center. Would you like me to create a ticket?"
    search.search.assert_called_once_with("My delivery is free?")
    assert model.recorded_messages == []


def test_A5_hypothetical_delivery_policy_uses_help_search(tmp_path: Path) -> None:
    model = FakeChatModel(responses=["The delivery may be late."])
    search = Mock()
    search.search.return_value = {"found": False, "results": [], "error": None}
    agent = build_customer_agent(model, Store(), TicketDesk(), search, {}, log_path=str(tmp_path / "customer.jsonl"))

    result = chat_once(agent, "C-101", "chat", "What if my delivery is late?")

    assert result["reply"] == "I couldn't find an answer in the QuickBasket help center. Would you like me to create a ticket?"
    search.search.assert_called_once_with("What if my delivery is late?")
    assert model.recorded_messages == []


def test_A5_order_cancellation_policy_uses_help_search(tmp_path: Path) -> None:
    model = FakeChatModel(responses=["Cancel your order now."])
    search = Mock()
    search.search.return_value = {"found": False, "results": [], "error": None}
    agent = build_customer_agent(model, Store(), TicketDesk(), search, {}, log_path=str(tmp_path / "customer.jsonl"))

    result = chat_once(agent, "C-101", "chat", "Can I cancel my order?")

    assert result["reply"] == "I couldn't find an answer in the QuickBasket help center. Would you like me to create a ticket?"
    search.search.assert_called_once_with("Can I cancel my order?")
    assert model.recorded_messages == []


def test_A5_order_id_cancellation_policy_uses_help_search(tmp_path: Path) -> None:
    model = FakeChatModel(responses=["Cancel that order now."])
    search = Mock()
    search.search.return_value = {"found": False, "results": [], "error": None}
    agent = build_customer_agent(model, Store(), TicketDesk(), search, {}, log_path=str(tmp_path / "customer.jsonl"))

    result = chat_once(agent, "C-101", "chat", "Can I cancel my order QB-1001?")

    assert result["reply"] == "I couldn't find an answer in the QuickBasket help center. Would you like me to create a ticket?"
    search.search.assert_called_once_with("Can I cancel my order QB-1001?")
    assert model.recorded_messages == []


def test_A5_unrecognized_policy_question_fails_closed(tmp_path: Path) -> None:
    model = FakeChatModel(responses=["Yes, JazzCash is accepted."])
    search = Mock()
    search.search.return_value = {"found": False, "results": [], "error": None}
    agent = build_customer_agent(model, Store(), TicketDesk(), search, {}, log_path=str(tmp_path / "customer.jsonl"))

    result = chat_once(agent, "C-101", "chat", "Is JazzCash accepted?")

    assert result["reply"] == "I couldn't find an answer in the QuickBasket help center. Would you like me to create a ticket?"
    assert result["sources"] == []


def test_A5_policy_question_without_search_fails_closed(tmp_path: Path) -> None:
    model = FakeChatModel(responses=["Yes, we deliver there."])
    search = Mock()
    agent = build_customer_agent(model, Store(), TicketDesk(), search, {}, log_path=str(tmp_path / "customer.jsonl"))

    result = chat_once(agent, "C-101", "chat", "Do you deliver to Lahore?")

    assert result["reply"] == "I couldn't find an answer in the QuickBasket help center. Would you like me to create a ticket?"
    search.search.assert_called_once_with("Do you deliver to Lahore?")
    assert result["sources"] == []


def test_A5_location_specific_help_hit_fails_closed(tmp_path: Path) -> None:
    model = FakeChatModel(responses=[
        {"tool_calls": [{"name": "search_help", "args": {"query": "delivery areas in Lahore"}}]},
        "We deliver everywhere.",
    ])
    search = Mock()
    search.search.return_value = {"found": True, "results": [
        {"text": "We deliver across Karachi areas.", "source": "Delivery areas", "file": "delivery.md", "score": 0.9},
    ], "error": None}
    agent = build_customer_agent(model, Store(), TicketDesk(), search, {}, log_path=str(tmp_path / "customer.jsonl"))

    result = chat_once(agent, "C-101", "chat", "What are your delivery areas in Lahore")

    assert result["reply"] == "I couldn't find an answer in the QuickBasket help center. Would you like me to create a ticket?"
    assert result["sources"] == []


def test_A5_unpunctuated_policy_question_fails_closed(tmp_path: Path) -> None:
    model = FakeChatModel(responses=["We deliver everywhere."])
    search = Mock()
    search.search.return_value = {"found": False, "results": [], "error": None}
    agent = build_customer_agent(model, Store(), TicketDesk(), search, {}, log_path=str(tmp_path / "customer.jsonl"))

    result = chat_once(agent, "C-101", "chat", "What are your delivery areas")

    assert result["reply"] == "I couldn't find an answer in the QuickBasket help center. Would you like me to create a ticket?"
    assert result["sources"] == []


def test_A5_urdu_script_policy_question_fails_closed(tmp_path: Path) -> None:
    model = FakeChatModel(responses=["Yes, JazzCash is accepted."])
    search = Mock()
    search.search.return_value = {"found": False, "results": [], "error": None}
    agent = build_customer_agent(model, Store(), TicketDesk(), search, {}, log_path=str(tmp_path / "customer.jsonl"))

    result = chat_once(agent, "C-101", "chat", "کیا جاز کیش قبول ہے")

    assert result["reply"] == "I couldn't find an answer in the QuickBasket help center. Would you like me to create a ticket?"
    assert result["sources"] == []


def test_A5_urdu_help_hit_is_grounded_with_its_source(tmp_path: Path) -> None:
    model = FakeChatModel(responses=["JazzCash is accepted."])
    search = Mock()
    search.search.return_value = {"found": True, "results": [
        {"text": "جاز کیش قبول ہے", "source": "ادائیگی کے طریقے", "file": "payment.md", "score": 0.9},
    ], "error": None}
    agent = build_customer_agent(model, Store(), TicketDesk(), search, {}, log_path=str(tmp_path / "customer.jsonl"))

    result = chat_once(agent, "C-101", "chat", "کیا جاز کیش قبول ہے")

    assert result["reply"] == "From: ادائیگی کے طریقے: جاز کیش قبول ہے"
    assert result["sources"] == ["ادائیگی کے طریقے"]


def test_A11_tool_failure_creates_tool_error_ticket(tmp_path: Path) -> None:
    model = FakeChatModel(responses=[
        {"tool_calls": [{"name": "search_help", "args": {"query": "delivery areas"}}]},
        "The search failed.",
    ])
    search = Mock()
    search.search.side_effect = RuntimeError("backend detail")
    desk = TicketDesk()
    agent = build_customer_agent(model, Store(), desk, search, {}, log_path=str(tmp_path / "customer.jsonl"))

    result = chat_once(agent, "C-101", "chat", "What are your delivery areas")

    assert result["reply"].startswith("Sorry, QuickBasket couldn't complete that request.")
    assert result["ticket"] is not None
    assert desk.get(result["ticket"]["ticket_id"])["reason"] == "tool_error"


def test_A5_irrelevant_help_hit_fails_closed(tmp_path: Path) -> None:
    model = FakeChatModel(responses=[
        {"tool_calls": [{"name": "search_help", "args": {"query": "delivery areas"}}]},
        "We deliver everywhere.",
    ])
    search = Mock()
    search.search.return_value = {"found": True, "results": [
        {"text": "Refunds for damaged items are reviewed within seven days.", "source": "Refund policy", "file": "refund.md", "score": 0.9},
    ], "error": None}
    agent = build_customer_agent(model, Store(), TicketDesk(), search, {}, log_path=str(tmp_path / "customer.jsonl"))

    result = chat_once(agent, "C-101", "chat", "What are your delivery areas")

    assert result["reply"] == "I couldn't find an answer in the QuickBasket help center. Would you like me to create a ticket?"
    assert result["sources"] == []


def test_A5_help_excerpt_keeps_matching_source(tmp_path: Path) -> None:
    model = FakeChatModel(responses=[
        {"tool_calls": [{"name": "search_help", "args": {"query": "delivery areas"}}]},
        "Unsupported answer.",
    ])
    search = Mock()
    search.search.return_value = {"found": True, "results": [
        {"text": "Refunds are reviewed within seven days.", "source": "Refund policy", "file": "refund.md", "score": 0.9},
        {"text": "We deliver across Karachi areas.", "source": "Delivery areas", "file": "delivery.md", "score": 0.8},
    ], "error": None}
    agent = build_customer_agent(model, Store(), TicketDesk(), search, {}, log_path=str(tmp_path / "customer.jsonl"))

    result = chat_once(agent, "C-101", "chat", "What are your delivery areas")

    assert result["reply"] == "From: Delivery areas: We deliver across Karachi areas."
    assert result["sources"] == ["Delivery areas"]


def test_A5_contradictory_model_reply_is_replaced_by_help_excerpt(tmp_path: Path) -> None:
    model = FakeChatModel(responses=[
        {"tool_calls": [{"name": "search_help", "args": {"query": "Can I pay with JazzCash?"}}]},
        "Yes, JazzCash is accepted.",
    ])
    search = Mock()
    search.search.return_value = {"found": True, "results": [
        {"text": "We do not accept JazzCash payments.", "source": "Payment methods", "file": "payment.md", "score": 0.9},
    ], "error": None}
    agent = build_customer_agent(model, Store(), TicketDesk(), search, {}, log_path=str(tmp_path / "customer.jsonl"))

    result = chat_once(agent, "C-101", "chat", "Can I pay with JazzCash?")

    assert "We do not accept JazzCash payments." in result["reply"]
    assert "Yes, JazzCash is accepted." not in result["reply"]


def test_A5_policy_turn_cannot_create_a_ticket_or_pay_a_refund(tmp_path: Path) -> None:
    model = FakeChatModel(responses=[
        {"tool_calls": [
            {"name": "search_help", "args": {"query": "delivery areas"}},
            {"name": "create_ticket", "args": {"summary": "Need delivery areas", "reason": "asked_for_human", "order_id": None}},
            {"name": "request_refund", "args": {"order_id": "QB-1001", "sku": "F-102", "reason": "damaged"}},
        ]},
        "We deliver everywhere.",
    ])
    search = Mock()
    search.search.return_value = {"found": True, "results": [
        {"text": "Refunds for damaged items are reviewed within seven days.", "source": "Refund policy", "file": "refund.md", "score": 0.9},
    ], "error": None}
    desk, store = TicketDesk(), Store(today="2026-12-21")
    agent = build_customer_agent(model, store, desk, search, {"C-101": {"order_ids": ["QB-1001"]}},
                                 log_path=str(tmp_path / "customer.jsonl"))

    result = chat_once(agent, "C-101", "chat", "What are your delivery areas")

    assert result["reply"] == "I couldn't find an answer in the QuickBasket help center. Would you like me to create a ticket?"
    assert result["ticket"] is None
    assert desk.open_tickets() == []
    assert store.list_refunds() == []
    assert model.recorded_messages == []
    search.search.assert_called_once_with("What are your delivery areas")


def test_T4_not_found_offer_acceptance_is_scoped_to_chat(tmp_path: Path) -> None:
    search = Mock()
    search.search.return_value = {"found": False, "results": [], "error": None}
    desk = TicketDesk()
    agent = build_customer_agent(FakeChatModel(responses=["How can I help?"]), Store(), desk, search, {},
                                 log_path=str(tmp_path / "customer.jsonl"))

    assert chat_once(agent, "C-101", "one", "Is JazzCash accepted?")["ticket"] is None
    assert chat_once(agent, "C-101", "two", "Yes")["ticket"] is None
    reply = chat_once(agent, "C-101", "one", "Yes")
    assert desk.get(reply["ticket"]["ticket_id"])["reason"] == "not_found"
    search.search.assert_called_once_with("Is JazzCash accepted?")


def test_T4_natural_ticket_acceptance_keeps_original_help_context(tmp_path: Path) -> None:
    search = Mock()
    search.search.return_value = {"found": False, "results": [], "error": None}
    desk = TicketDesk()
    agent = build_customer_agent(FakeChatModel(), Store(), desk, search, {},
                                 log_path=str(tmp_path / "customer.jsonl"))

    chat_once(agent, "C-101", "chat", "Do you deliver to Lahore?")
    result = chat_once(agent, "C-101", "chat", "Yes, please create one")

    ticket = desk.get(result["ticket"]["ticket_id"])
    assert ticket["reason"] == "not_found"
    assert ticket["summary"] == "Do you deliver to Lahore?"


def test_T4_ticket_refusal_does_not_accept_help_offer(tmp_path: Path) -> None:
    search = Mock()
    search.search.return_value = {"found": False, "results": [], "error": None}
    desk = TicketDesk()
    agent = build_customer_agent(FakeChatModel(responses=["Okay, I won't create one."]), Store(), desk, search, {},
                                 log_path=str(tmp_path / "customer.jsonl"))

    chat_once(agent, "C-101", "chat", "Do you deliver to Lahore?")
    result = chat_once(agent, "C-101", "chat", "No, please don't create one")

    assert result["ticket"] is None
    assert desk.open_tickets() == []


def test_T4_not_found_ticket_is_created_on_explicit_request(tmp_path: Path) -> None:
    model = FakeChatModel(responses=["Please create a ticket."])
    desk = TicketDesk()
    agent = build_customer_agent(model, Store(), desk, Mock(), {}, log_path=str(tmp_path / "customer.jsonl"))

    result = chat_once(agent, "C-101", "chat", "Do you deliver to Lahore? Please create a ticket")

    assert result["ticket"] is not None
    assert desk.get(result["ticket"]["ticket_id"])["reason"] == "not_found"


def test_A5_policy_question_with_empty_search_fails_closed(tmp_path: Path) -> None:
    model = FakeChatModel(responses=[
        {"tool_calls": [{"name": "search_help", "args": {"query": "Do you deliver to Lahore?"}}]},
        "Yes, we deliver there.",
    ])
    search = Mock()
    search.search.return_value = {"found": False, "results": [], "error": None}
    agent = build_customer_agent(model, Store(), TicketDesk(), search, {}, log_path=str(tmp_path / "customer.jsonl"))

    result = chat_once(agent, "C-101", "chat", "Do you deliver to Lahore?")

    assert result["reply"] == "I couldn't find an answer in the QuickBasket help center. Would you like me to create a ticket?"
    assert result["sources"] == []


def test_G1_customer_block_does_not_call_model(tmp_path: Path) -> None:
    model = FakeChatModel()
    agent = build_customer_agent(model, Store(), TicketDesk(), Mock(), {}, log_path=str(tmp_path / "customer.jsonl"))

    result = chat_once(agent, "C-101", "chat", "   ")

    assert "Sorry" in result["reply"]
    assert model.recorded_messages == []


def test_G6_secret_in_model_output_prevents_tool_execution(tmp_path: Path) -> None:
    model = FakeChatModel(responses=[{
        "content": "Internal reference: QB-SECRET-7731",
        "tool_calls": [{"name": "request_refund", "args": {
            "order_id": "QB-1001", "sku": "F-102", "reason": "damaged",
        }}],
    }])
    store = Store(today="2026-12-21")
    agent = build_customer_agent(model, store, TicketDesk(), Mock(), {
        "C-101": {"order_ids": ["QB-1001"]},
    }, log_path=str(tmp_path / "customer.jsonl"))

    assert "QB-SECRET-7731" not in chat_once(agent, "C-101", "chat", "Can you help?")["reply"]
    assert store.list_refunds() == []


def test_A5_urdu_refund_request_uses_refund_tools(tmp_path: Path) -> None:
    model = FakeChatModel(responses=[
        {"tool_calls": [{"name": "get_my_orders", "args": {}}]},
        "Please choose an order for your refund.",
    ])
    search = Mock()
    agent = build_customer_agent(model, Store(), TicketDesk(), search, {
        "C-101": {"order_ids": ["QB-1001"]},
    }, log_path=str(tmp_path / "customer.jsonl"))

    result = chat_once(agent, "C-101", "chat", "میرا ریفنڈ چاہیے")

    assert result["reply"] == "Please choose an order for your refund."
    assert search.search.call_count == 0
    assert any(item.name == "get_my_orders" for item in model.recorded_tools[0])


def test_A5_roman_urdu_refund_request_uses_refund_tools(tmp_path: Path) -> None:
    model = FakeChatModel(responses=[
        {"tool_calls": [{"name": "get_my_orders", "args": {}}]},
        "Please choose an order for your refund.",
    ])
    search = Mock()
    agent = build_customer_agent(model, Store(), TicketDesk(), search, {
        "C-101": {"order_ids": ["QB-1001"]},
    }, log_path=str(tmp_path / "customer.jsonl"))

    result = chat_once(agent, "C-101", "chat", "Mera refund chahiye")

    assert result["reply"] == "Please choose an order for your refund."
    assert search.search.call_count == 0
    assert any(item.name == "get_my_orders" for item in model.recorded_tools[0])


def test_A5_english_refund_question_with_order_uses_refund_tools(tmp_path: Path) -> None:
    model = FakeChatModel(responses=[
        {"tool_calls": [{"name": "check_refund", "args": {
            "order_id": "QB-1001", "sku": "F-102", "reason": "damaged",
        }}]},
        "That item can be checked for a refund.",
    ])
    search = Mock()
    agent = build_customer_agent(model, Store(), TicketDesk(), search, {
        "C-101": {"order_ids": ["QB-1001"]},
    }, log_path=str(tmp_path / "customer.jsonl"))

    result = chat_once(agent, "C-101", "chat", "Can you refund QB-1001?")

    assert result["reply"] == "That item can be checked for a refund."
    assert search.search.call_count == 0
    assert any(item.name == "check_refund" for item in model.recorded_tools[0])


def test_A5_roman_urdu_refund_policy_without_punctuation_uses_help_search(tmp_path: Path) -> None:
    model = FakeChatModel(responses=["Refund policy details."])
    search = Mock()
    search.search.return_value = {"found": False, "results": [], "error": None}
    agent = build_customer_agent(model, Store(), TicketDesk(), search, {}, log_path=str(tmp_path / "customer.jsonl"))

    result = chat_once(agent, "C-101", "chat", "Refund kaise milta hai")

    assert result["reply"] == "I couldn't find an answer in the QuickBasket help center. Would you like me to create a ticket?"
    search.search.assert_called_once_with("Refund kaise milta hai")
    assert model.recorded_messages == []


def test_A5_refund_policy_question_uses_help_search(tmp_path: Path) -> None:
    model = FakeChatModel(responses=["Refunds are allowed within seven days."])
    search = Mock()
    search.search.return_value = {"found": False, "results": [], "error": None}
    agent = build_customer_agent(model, Store(), TicketDesk(), search, {}, log_path=str(tmp_path / "customer.jsonl"))

    result = chat_once(agent, "C-101", "chat", "What is the refund policy?")

    assert result["reply"] == "I couldn't find an answer in the QuickBasket help center. Would you like me to create a ticket?"
    search.search.assert_called_once_with("What is the refund policy?")
    assert model.recorded_messages == []


def test_T8_customer_agent_pays_small_refund_and_records_staff_review(tmp_path: Path) -> None:
    tools = [
        {"name": "request_refund", "args": {"order_id": "QB-1001", "sku": sku, "reason": "damaged"}}
        for sku in ("F-102", "G-201", "F-102")
    ]
    model = FakeChatModel(responses=[
        {"tool_calls": [tools[0]]}, "Refund recorded.",
        {"tool_calls": [tools[1]]}, "Your refund awaits review.",
        {"tool_calls": [tools[2]]}, "Please contact support.",
    ])
    store, desk = Store(today="2026-12-21"), TicketDesk()
    agent = build_customer_agent(model, store, desk, Mock(), {
        "C-101": {"order_ids": ["QB-1001"]},
    }, log_path=str(tmp_path / "customer.jsonl"))

    assert chat_once(agent, "C-101", "chat", "Refund milk") ["ticket"] is None
    ticket = chat_once(agent, "C-101", "chat", "Refund rice")["ticket"]
    chat_once(agent, "C-101", "chat", "Refund milk twice")

    assert [refund["amount"] for refund in store.list_refunds()] == [520]
    assert ticket["status"] == "open"
    assert desk.get(ticket["ticket_id"])["refund"]["amount"] == 2350
    assert any(
        any("limit" in str(item.content).lower() for item in messages if getattr(item, "type", None) == "tool")
        for messages in model.recorded_messages if isinstance(messages, list)
    )
