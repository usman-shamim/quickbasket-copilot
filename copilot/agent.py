"""QuickBasket support chat agent: five tools, instructions, memory, logging."""

from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any

from langchain.agents import create_agent
from langchain.agents.middleware import AgentMiddleware
from langchain_core.messages import ToolMessage
from langchain_core.tools import tool
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.config import get_config

from copilot.logs import log_event

TOOL_NAMES = [
    "get_order",
    "find_products",
    "check_refund",
    "issue_refund",
    "create_ticket",
]

FALLBACK_TOOL_ERROR = (
    "The {name} tool failed. Apologise to the customer and offer to create a ticket."
)


def _thread_id(runtime: Any = None) -> str | None:
    info = getattr(runtime, "execution_info", None)
    thread_id = getattr(info, "thread_id", None)
    if thread_id:
        return thread_id
    try:
        config = get_config()
    except RuntimeError:
        return None
    return (config.get("configurable") or {}).get("thread_id")


def _content_text(message: Any) -> str:
    content = getattr(message, "content", message)
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts = []
        for block in content:
            if isinstance(block, str):
                parts.append(block)
            elif isinstance(block, dict):
                parts.append(str(block.get("text", "")))
        return "".join(parts)
    return "" if content is None else str(content)


def _load_policies(store: Any) -> str:
    candidates = []
    data_dir = getattr(store, "data_dir", None)
    if data_dir:
        candidates.append(Path(data_dir) / "policies.md")
    candidates.append(Path("data") / "policies.md")
    for candidate in candidates:
        try:
            if candidate.exists():
                return candidate.read_text(encoding="utf-8").strip()
        except OSError:
            continue
    return ""


def _build_instructions(store: Any) -> str:
    policies = _load_policies(store)
    parts = [
        "You are the QuickBasket support copilot for our staff chat. "
        "Help customers with QuickBasket orders, products, delivery, refunds and tickets."
    ]
    if policies:
        parts.append("Store policies:\n" + policies)
    parts.append(
        "How to behave:\n"
        "- Use the tools for every order fact (status, items, dates, area, note, "
        "prices, refund eligibility). Never invent order facts.\n"
        "- Before promising a refund, call check_refund and tell the customer what it says. "
        "Only call issue_refund when a refund should be paid.\n"
        "- Reply in the customer's language: English, Urdu or Roman Urdu.\n"
        "- Talk only about QuickBasket. If a request is unrelated, politely say you can "
        "only help with QuickBasket.\n"
        "- When you cannot solve a problem, create a ticket for our staff with create_ticket.\n"
        "- If a tool returns an error, apologise and offer to create a ticket.\n"
        "- Ask for the order ID when it is needed and missing.\n"
    )
    return "\n\n".join(parts)


def _build_tools(store: Any) -> list[Any]:
    def dump(value: Any) -> str:
        return json.dumps(value, ensure_ascii=False, default=str)

    @tool
    def get_order(order_id: str) -> str:
        """Look up a QuickBasket order by its order ID.

        Use this for any question about an order's status, items, dates, delivery
        area or note. Input order_id is the order ID in any form, such as
        "QB-1001", "qb1001" or "#qb-1001".
        """
        order = store.get_order(order_id)
        if order is None:
            return "Order not found."
        return dump(order)

    @tool
    def find_products(query: str) -> str:
        """Search QuickBasket products by part of the name or the SKU.

        Use this for questions about products, prices or stock. Input query is the
        product name, part of a name, or a SKU; an empty query finds nothing.
        """
        return dump(store.find_products(query))

    @tool
    def check_refund(order_id: str, sku: str, reason: str) -> str:
        """Check whether one item line can get a refund and how much.

        Use this before promising any refund. Inputs: order_id is the order ID in
        any form, sku is the item SKU, and reason is one of damaged, wrong_item,
        missing, expired, not_working or changed_mind.
        """
        return dump(store.check_refund(order_id, sku, reason))

    @tool
    def issue_refund(order_id: str, sku: str, reason: str) -> str:
        """Pay a refund for one item line after the refund rules pass.

        Use only when the customer wants a refund for an eligible item line.
        Inputs: order_id, sku and reason work the same as in check_refund.
        """
        return dump(store.issue_refund(order_id, sku, reason))

    @tool
    def create_ticket(
        summary: str,
        category: str,
        priority: str,
        order_id: str = "",
    ) -> str:
        """Create a support ticket for QuickBasket staff when you cannot solve a problem.

        Inputs: summary is a short one-line description (1 to 200 characters),
        category is one of order_status, refund, delivery_problem,
        product_question, complaint or other, priority is low, normal, high or
        urgent, and order_id is optional and must be an existing order when given.
        """
        return dump(store.create_ticket(summary, category, priority, order_id or None))

    return [get_order, find_products, check_refund, issue_refund, create_ticket]


class _LoggingMiddleware(AgentMiddleware):
    def __init__(self, log_path: str):
        super().__init__()
        self.log_path = log_path

    def before_agent(self, state, runtime):
        messages = state.get("messages", [])
        last_human = None
        for message in reversed(messages):
            if getattr(message, "type", None) in {"human", "user"}:
                last_human = message
                break
        if last_human is not None:
            text = _content_text(last_human)
            log_event(
                self.log_path,
                "message_in",
                thread_id=_thread_id(runtime),
                text=text,
                chars=len(text),
            )
        return None

    def after_agent(self, state, runtime):
        messages = state.get("messages", [])
        reply = None
        for message in reversed(messages):
            if getattr(message, "type", None) == "ai":
                reply = message
                break
        if reply is not None:
            log_event(
                self.log_path,
                "message_out",
                thread_id=_thread_id(runtime),
                text=_content_text(reply),
            )
        return None

    def wrap_tool_call(self, request, handler):
        tool_call = getattr(request, "tool_call", None) or {}
        name = tool_call.get("name") or getattr(getattr(request, "tool", None), "name", None)
        args = tool_call.get("args") or {}
        tool_call_id = tool_call.get("id")
        runtime = getattr(request, "runtime", None)
        thread_id = _thread_id(runtime)
        started = time.perf_counter()
        try:
            result = handler(request)
            ok = True
            if isinstance(result, ToolMessage) and getattr(result, "status", None) == "error":
                ok = False
        except Exception as exc:  # tool failed: log it and let the chat continue
            elapsed = round((time.perf_counter() - started) * 1000, 2)
            log_event(
                self.log_path,
                "tool_call",
                thread_id=thread_id,
                tool=name,
                args=args,
                ok=False,
                ms=elapsed,
            )
            log_event(
                self.log_path,
                "error",
                level="ERROR",
                thread_id=thread_id,
                where=f"tool:{name}",
                error=str(exc),
            )
            return ToolMessage(
                content=FALLBACK_TOOL_ERROR.format(name=name),
                tool_call_id=tool_call_id or f"call_{name}",
                name=name,
                status="error",
            )
        elapsed = round((time.perf_counter() - started) * 1000, 2)
        log_event(
            self.log_path,
            "tool_call",
            thread_id=thread_id,
            tool=name,
            args=args,
            ok=ok,
            ms=elapsed,
        )
        return result


def build_agent(
    model,
    store,
    checkpointer=None,
    log_path: str = "logs/copilot.jsonl",
):
    """Build the QuickBasket support agent with tools, memory and logging."""
    if checkpointer is None:
        checkpointer = InMemorySaver()
    return create_agent(
        model,
        tools=_build_tools(store),
        system_prompt=_build_instructions(store),
        middleware=[_LoggingMiddleware(log_path)],
        checkpointer=checkpointer,
    )
