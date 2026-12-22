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
    model = FakeChatModel(responses=[
        {"tool_calls": [{"name": "search_help", "args": {"query": "Delivery"}}]},
        "Here are the delivery times.", "Hello.", "Hello again.",
    ])
    search = Mock()
    search.search.return_value = {"found": True, "results": [
        {"text": "Delivery runs daily.", "source": "Delivery › Times", "file": "delivery.md", "score": 0.8},
    ], "error": None}
    agent = build_customer_agent(model, Store(), TicketDesk(), search, {}, log_path=str(tmp_path / "customer.jsonl"))

    assert chat_once(agent, "C-101", "same", "When do you deliver?")["sources"] == ["Delivery › Times"]
    assert chat_once(agent, "C-101", "same", "Thanks!")["sources"] == []
    assert chat_once(agent, "C-102", "same", "Hello")["sources"] == []
    assert any(message.content == "When do you deliver?" for message in model.recorded_messages[2])
    assert all(message.content != "When do you deliver?" for message in model.recorded_messages[3])


def test_G1_customer_block_does_not_call_model(tmp_path: Path) -> None:
    model = FakeChatModel()
    agent = build_customer_agent(model, Store(), TicketDesk(), Mock(), {}, log_path=str(tmp_path / "customer.jsonl"))

    result = chat_once(agent, "C-101", "chat", "   ")

    assert "Sorry" in result["reply"]
    assert model.recorded_messages == []
