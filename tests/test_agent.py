"""Agent tests for R24 to R29 with the scripted fake model."""

from __future__ import annotations

import json
from pathlib import Path
from types import SimpleNamespace

from langchain_core.messages import ToolMessage
from copilot import cli
from copilot.agent import TOOL_NAMES, _LoggingMiddleware, build_agent
from copilot.store import Store
from tests.fakes import FakeChatModel

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
TODAY = "2026-12-21"


def make_store() -> Store:
    return Store(data_dir=str(DATA_DIR), today=TODAY)


def read_events(log_path) -> list[dict]:
    path = Path(log_path)
    if not path.exists():
        return []
    return [
        json.loads(line)
        for line in path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]


def test_R24a_tool_names_and_tools_are_exact():
    assert TOOL_NAMES == [
        "get_order",
        "find_products",
        "check_refund",
        "issue_refund",
        "create_ticket",
    ]
    model = FakeChatModel(responses=["Hello"])
    store = make_store()
    agent = build_agent(model, store, log_path="logs/test_agent.jsonl")
    agent.invoke(
        {"messages": [{"role": "user", "content": "Hi"}]},
        config={"configurable": {"thread_id": "r24a"}},
    )
    bound = model.recorded_tools[0]
    assert [getattr(tool, "name", tool) for tool in bound] == TOOL_NAMES
    assert all(tool.description for tool in bound)


def test_R24b_tools_call_store_and_return_text(tmp_path):
    model = FakeChatModel(
        responses=[
            {
                "tool_calls": [
                    {"name": "get_order", "args": {"order_id": "QB-1001"}},
                    {"name": "find_products", "args": {"query": "rice"}},
                    {
                        "name": "check_refund",
                        "args": {"order_id": "QB-1001", "sku": "F-102", "reason": "damaged"},
                    },
                    {
                        "name": "create_ticket",
                        "args": {
                            "summary": "Customer needs help",
                            "category": "refund",
                            "priority": "normal",
                            "order_id": "QB-1001",
                        },
                    },
                ]
            },
            "All done.",
        ]
    )
    store = make_store()
    agent = build_agent(model, store, log_path=str(tmp_path / "agent.jsonl"))
    result = agent.invoke(
        {"messages": [{"role": "user", "content": "Check order QB-1001"}]},
        config={"configurable": {"thread_id": "r24b"}},
    )
    tool_messages = {
        getattr(m, "name", None): m.content
        for m in result["messages"]
        if getattr(m, "type", None) == "tool"
    }
    order = json.loads(tool_messages["get_order"])
    assert order["order_id"] == "QB-1001"
    assert order["phone"] == "0300-*****67"
    products = json.loads(tool_messages["find_products"])
    assert products[0]["sku"] == "G-201"
    refund_check = json.loads(tool_messages["check_refund"])
    assert refund_check["eligible"] is True
    assert refund_check["amount"] == 520
    ticket = json.loads(tool_messages["create_ticket"])
    assert ticket == {"ok": True, "ticket_id": "T-0001"}
    assert store.list_tickets()[0]["summary"] == "Customer needs help"


def test_R24b_get_order_unknown_returns_not_found(tmp_path):
    model = FakeChatModel(
        responses=[
            {"tool_calls": [{"name": "get_order", "args": {"order_id": "QB-9999"}}]},
            "Order not found.",
        ]
    )
    agent = build_agent(model, make_store(), log_path=str(tmp_path / "agent.jsonl"))
    result = agent.invoke(
        {"messages": [{"role": "user", "content": "Where is QB-9999?"}]},
        config={"configurable": {"thread_id": "r24b2"}},
    )
    tool_messages = [m for m in result["messages"] if getattr(m, "type", None) == "tool"]
    assert tool_messages[0].content == "Order not found."


def test_R25a_instructions_include_policies_and_behaviour(tmp_path):
    model = FakeChatModel(responses=["Hello"])
    agent = build_agent(model, make_store(), log_path=str(tmp_path / "agent.jsonl"))
    agent.invoke(
        {"messages": [{"role": "user", "content": "Hi"}]},
        config={"configurable": {"thread_id": "r25a"}},
    )
    system = model.recorded_messages[0][0]
    assert getattr(system, "type", None) == "system"
    prompt = system.content
    assert "Delivery fee is Rs 150" in prompt
    assert "Cash on delivery" in prompt
    for phrase in [
        "Never invent",
        "check_refund",
        "English, Urdu or Roman Urdu",
        "QuickBasket",
        "create_ticket",
    ]:
        assert phrase in prompt


def test_R26a_same_chat_remembers_earlier_messages(tmp_path):
    model = FakeChatModel(responses=["First reply", "Second reply"])
    agent = build_agent(model, make_store(), log_path=str(tmp_path / "agent.jsonl"))
    config = {"configurable": {"thread_id": "r26a"}}
    agent.invoke(
        {"messages": [{"role": "user", "content": "My name is Ayesha"}]},
        config=config,
    )
    agent.invoke(
        {"messages": [{"role": "user", "content": "What is my name?"}]},
        config=config,
    )
    second_call_messages = model.recorded_messages[1]
    contents = [str(getattr(m, "content", "")) for m in second_call_messages]
    assert any("My name is Ayesha" in text for text in contents)
    assert any("First reply" in text for text in contents)
    assert any("What is my name?" in text for text in contents)


def test_R26b_different_chats_share_nothing(tmp_path):
    model = FakeChatModel(responses=["Okay apple", "Nothing, new chat"])
    agent = build_agent(model, make_store(), log_path=str(tmp_path / "agent.jsonl"))
    agent.invoke(
        {"messages": [{"role": "user", "content": "Remember apple"}]},
        config={"configurable": {"thread_id": "chat-a"}},
    )
    agent.invoke(
        {"messages": [{"role": "user", "content": "What did I say?"}]},
        config={"configurable": {"thread_id": "chat-b"}},
    )
    second_chat_messages = model.recorded_messages[1]
    contents = [str(getattr(m, "content", "")) for m in second_chat_messages]
    assert not any("Remember apple" in text for text in contents)


def test_R27a_cli_chat_shows_tool_steps_new_and_exit(tmp_path, monkeypatch, capsys):
    model = FakeChatModel(
        responses=[
            {"tool_calls": [{"name": "get_order", "args": {"order_id": "QB-1001"}}]},
            "Order QB-1001 was delivered.",
            "Hello again reply.",
        ]
    )
    inputs = iter(["Where is order QB-1001?", "new", "Hello again", "exit"])
    monkeypatch.setattr("builtins.input", lambda prompt="": next(inputs))
    monkeypatch.setattr(cli, "DEFAULT_LOG_PATH", str(tmp_path / "chat.jsonl"))
    monkeypatch.setattr(cli, "get_model", lambda: model)
    monkeypatch.setattr(cli, "Store", make_store)
    assert cli.main(["chat"]) == 0
    output = capsys.readouterr().out
    assert "get_order" in output
    assert "Copilot > Order QB-1001 was delivered." in output
    assert "Started a new chat." in output
    assert "Copilot > Hello again reply." in output
    # The second chat (third model call) must not contain the first chat message.
    second_chat_contents = [
        str(getattr(m, "content", "")) for m in model.recorded_messages[2]
    ]
    assert not any("Where is order QB-1001?" in text for text in second_chat_contents)
    assert any("Hello again" in text for text in second_chat_contents)


def test_R28a_tool_error_does_not_crash_chat(tmp_path):
    class BrokenStore(Store):
        def get_order(self, order_id):
            raise RuntimeError("store exploded")

    model = FakeChatModel(
        responses=[
            {"tool_calls": [{"name": "get_order", "args": {"order_id": "QB-1001"}}]},
            "Sorry, I could not check that. Would you like me to create a ticket?",
            "Still here.",
        ]
    )
    store = BrokenStore(data_dir=str(DATA_DIR), today=TODAY)
    log_path = tmp_path / "agent.jsonl"
    agent = build_agent(model, store, log_path=str(log_path))
    config = {"configurable": {"thread_id": "r28a"}}
    result = agent.invoke(
        {"messages": [{"role": "user", "content": "Where is QB-1001?"}]},
        config=config,
    )
    assert result["messages"][-1].content.startswith("Sorry")
    second = agent.invoke(
        {"messages": [{"role": "user", "content": "Thanks"}]},
        config=config,
    )
    assert second["messages"][-1].content == "Still here."
    events = read_events(log_path)
    failed_calls = [
        event
        for event in events
        if event["event"] == "tool_call" and event.get("ok") is False
    ]
    assert failed_calls and failed_calls[0]["tool"] == "get_order"
    errors = [event for event in events if event["event"] == "error"]
    assert errors and errors[0]["level"] == "ERROR"
    assert errors[0]["where"] == "tool:get_order"


def test_R28b_returned_tool_error_logs_and_returns_fallback(tmp_path):
    log_path = tmp_path / "agent.jsonl"
    middleware = _LoggingMiddleware(str(log_path))
    request = SimpleNamespace(
        tool_call={"name": "get_order", "args": {"order_id": "QB-1001"}, "id": "call-1"},
        tool=None,
        runtime=None,
    )
    error_result = ToolMessage(
        content="Order lookup failed.",
        tool_call_id="call-1",
        name="get_order",
        status="error",
    )

    result = middleware.wrap_tool_call(request, lambda _: error_result)

    assert isinstance(result, ToolMessage)
    assert result.content == (
        "The get_order tool failed. Apologise to the customer and offer to create a ticket."
    )
    assert result.status == "error"
    events = read_events(log_path)
    assert len(events) == 2
    assert events[0]["event"] == "tool_call"
    assert events[0]["tool"] == "get_order"
    assert events[0]["ok"] is False
    assert events[1]["event"] == "error"
    assert events[1]["level"] == "ERROR"
    assert events[1]["where"] == "tool:get_order"
    assert events[1]["error"] == "Order lookup failed."


def test_R29a_agent_uses_passed_model_not_real_model(tmp_path, monkeypatch):
    monkeypatch.delenv("MODEL", raising=False)
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    model = FakeChatModel(responses=["Using the fake model"])
    agent = build_agent(model, make_store(), log_path=str(tmp_path / "agent.jsonl"))
    result = agent.invoke(
        {"messages": [{"role": "user", "content": "Hello"}]},
        config={"configurable": {"thread_id": "r29a"}},
    )
    assert result["messages"][-1].content == "Using the fake model"
    assert len(model.recorded_messages) == 1


def test_L5b_agent_logs_message_in_out_and_tool_call(tmp_path):
    model = FakeChatModel(
        responses=[
            {"tool_calls": [{"name": "get_order", "args": {"order_id": "QB-1001"}}]},
            "Order QB-1001 is delivered.",
        ]
    )
    log_path = tmp_path / "agent.jsonl"
    agent = build_agent(model, make_store(), log_path=str(log_path))
    user_text = "Where is QB-1001? Call me on 0300-1234567"
    agent.invoke(
        {"messages": [{"role": "user", "content": user_text}]},
        config={"configurable": {"thread_id": "chat-9"}},
    )
    events = read_events(log_path)
    by_event = {event["event"]: event for event in events}
    assert [event["event"] for event in events] == [
        "message_in",
        "tool_call",
        "message_out",
    ]
    message_in = by_event["message_in"]
    assert message_in["level"] == "INFO"
    assert message_in["thread_id"] == "chat-9"
    assert message_in["text"] == "Where is QB-1001? Call me on [PHONE]"
    assert message_in["chars"] == len(user_text)
    tool_call = by_event["tool_call"]
    assert tool_call["tool"] == "get_order"
    assert tool_call["args"] == {"order_id": "QB-1001"}
    assert tool_call["ok"] is True
    assert isinstance(tool_call["ms"], (int, float))
    assert tool_call["thread_id"] == "chat-9"
    message_out = by_event["message_out"]
    assert message_out["text"] == "Order QB-1001 is delivered."
    assert message_out["level"] == "INFO"
    assert message_out["thread_id"] == "chat-9"
