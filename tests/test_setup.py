"""Setup tests: data files, fake model inside an agent, and settings."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from langchain.agents import create_agent
from langchain.tools import tool

from copilot.config import get_model, store_today
from tests.fakes import FakeChatModel

DATA_DIR = Path(__file__).resolve().parent.parent / "data"


def test_S7a_data_files_load_25_orders_and_20_products():
    orders = json.loads((DATA_DIR / "orders.json").read_text(encoding="utf-8"))
    products = json.loads((DATA_DIR / "products.json").read_text(encoding="utf-8"))
    assert len(orders) == 25
    assert len(products) == 20


def test_S7b_fake_model_calls_one_tool_inside_agent():
    @tool
    def add(a: int, b: int) -> int:
        """Add two numbers."""
        return a + b

    model = FakeChatModel(
        responses=[
            {"tool_calls": [{"name": "add", "args": {"a": 2, "b": 3}}]},
            "The answer is 5.",
        ]
    )
    agent = create_agent(model, tools=[add])
    result = agent.invoke(
        {"messages": [{"role": "user", "content": "What is 2 + 3?"}]}
    )
    messages = result["messages"]
    tool_messages = [m for m in messages if getattr(m, "type", "") == "tool"]
    assert len(tool_messages) == 1
    assert str(tool_messages[0].content) == "5"
    assert messages[-1].content == "The answer is 5."
    assert len(model.recorded_messages) == 2


def test_S7_fake_model_records_structured_input():
    prompt = "Classify this customer request."
    model = FakeChatModel(structured_responses=[{"category": "refund"}])

    result = model.with_structured_output(dict).invoke(prompt)

    assert result == {"category": "refund"}
    assert model.recorded_messages == [prompt]


def test_S7c_settings_are_read_from_environment(monkeypatch):
    monkeypatch.setenv("STORE_TODAY", "2026-12-21")
    monkeypatch.setenv("MODEL", "openai:gpt-4.1-mini")
    monkeypatch.setenv("OPENAI_API_KEY", "test-key")
    monkeypatch.setenv("REQUESTS_PER_MINUTE", "6")

    assert store_today() == "2026-12-21"
    monkeypatch.setenv("STORE_TODAY", "2026-12-25")
    assert store_today() == "2026-12-25"

    model = get_model()
    assert getattr(model, "model_name", None) == "gpt-4.1-mini"

    monkeypatch.setenv("MODEL", "")
    with pytest.raises(RuntimeError, match="MODEL"):
        get_model()

    monkeypatch.setenv("MODEL", "openai:gpt-4.1-mini")
    monkeypatch.setenv("OPENAI_API_KEY", "")
    with pytest.raises(RuntimeError, match="OPENAI_API_KEY"):
        get_model()
