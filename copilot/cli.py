"""Terminal commands for the QuickBasket copilot."""

from __future__ import annotations

import argparse
import json
import uuid
from pathlib import Path
from typing import Any, Callable

from langgraph.types import Command

from copilot.agent import build_agent
from copilot.config import _env, get_model, get_pinecone_index
from copilot.knowledge import build_index
from copilot.logs import summarize_logs
from copilot.store import Store
from copilot.triage import triage_message
from copilot.tickets import TicketDesk, approve_refund_ticket, reject_refund_ticket

DEFAULT_LOG_PATH = "logs/copilot.jsonl"


def _message_text(message: Any) -> str:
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


def _ask_approval(action: dict[str, Any], store: Any, input_func, output_func):
    args = action.get("args") or {}
    order_id = str(args.get("order_id", ""))
    sku = str(args.get("sku", ""))
    reason = str(args.get("reason", ""))
    amount = 0
    try:
        check = store.check_refund(order_id, sku, reason)
        amount = int(check.get("amount", 0))
    except Exception:
        amount = 0
    output_func(
        f"Refund needs staff approval: order {order_id}, SKU {sku}, "
        f"reason {reason}, amount Rs {amount}"
    )
    answer = input_func("Approve? (y/n) > ").strip().lower()
    staff_reason = input_func("Reason > ").strip()
    if answer in {"y", "yes"}:
        return {"type": "approve"}, "approve", staff_reason
    return {"type": "reject", "message": staff_reason}, "reject", staff_reason


def _run_turn(agent, config, message, store, input_func, output_func):
    thread_id = config["configurable"]["thread_id"]
    result = agent.invoke(
        {"messages": [{"role": "user", "content": message}]},
        config=config,
    )
    while result.get("__interrupt__"):
        interrupt = result["__interrupt__"][0]
        value = getattr(interrupt, "value", None) or {}
        action_requests = value.get("action_requests", []) if isinstance(value, dict) else []
        pending_tool_calls = []
        for message in reversed(result.get("messages", [])):
            pending_tool_calls = list(getattr(message, "tool_calls", None) or [])
            if pending_tool_calls:
                break
        decisions = []
        approval_reasons = {}
        for action in action_requests:
            action_name = action.get("name")
            action_args = action.get("args") or {}
            call_index = next(
                (
                    index
                    for index, call in enumerate(pending_tool_calls)
                    if call.get("name") == action_name
                    and call.get("args") == action_args
                ),
                None,
            )
            if call_index is None:
                raise RuntimeError(
                    "Could not match an approval request to its pending tool call."
                )
            tool_call = pending_tool_calls.pop(call_index)
            tool_call_id = action.get("id") or tool_call.get("id")
            if not tool_call_id:
                raise RuntimeError(
                    "The pending approval tool call has no call ID."
                )
            decision, decision_type, staff_reason = _ask_approval(
                action, store, input_func, output_func
            )
            decisions.append(decision)
            if decision_type == "approve":
                approval_reasons[tool_call_id] = staff_reason
        resume_config = {
            "configurable": {
                "thread_id": thread_id,
                "approval_reasons": approval_reasons,
            }
        }
        result = agent.invoke(
            Command(resume={"decisions": decisions}),
            config=resume_config,
        )
    return result


def run_chat(
    model=None,
    store=None,
    log_path: str | None = None,
    input_func: Callable[[str], str] | None = None,
    output_func: Callable[[str], Any] = print,
) -> None:
    """Run the staff terminal chat with `new`, `exit` and approval prompts."""
    if input_func is None:
        input_func = input
    log_path = log_path or DEFAULT_LOG_PATH
    if model is None:
        model = get_model()
    if store is None:
        store = Store()
    agent = build_agent(model, store, log_path=log_path)
    thread_id = uuid.uuid4().hex
    output_func(
        "QuickBasket support chat. Type 'new' for a new chat, 'exit' to stop."
    )
    while True:
        try:
            line = input_func("You > ")
        except (EOFError, KeyboardInterrupt):
            break
        command = line.strip()
        if command == "exit":
            break
        if command == "new":
            thread_id = uuid.uuid4().hex
            output_func("Started a new chat.")
            continue
        config = {"configurable": {"thread_id": thread_id}}
        result = _run_turn(agent, config, line, store, input_func, output_func)
        messages = result.get("messages", [])
        start = 0
        for index, message in enumerate(messages):
            if getattr(message, "type", None) == "human" and _message_text(message) == line:
                start = index
        turn_messages = messages[start:]
        for message in turn_messages:
            for call in getattr(message, "tool_calls", None) or []:
                name = call.get("name")
                if name:
                    args_text = json.dumps(call.get("args", {}), ensure_ascii=False)
                    output_func(f"  tool: {name}({args_text})")
        reply = ""
        for message in reversed(turn_messages):
            if getattr(message, "type", None) == "ai":
                reply = _message_text(message)
                break
        output_func(f"Copilot > {reply}")


def _format_log_line(raw_line: str) -> str:
    try:
        record = json.loads(raw_line)
    except json.JSONDecodeError:
        return raw_line
    parts = [
        str(record.get("time", "")),
        str(record.get("level", "")),
        str(record.get("event", "")),
    ]
    if record.get("thread_id"):
        parts.append(f"[{record['thread_id']}]")
    if "text" in record:
        parts.append(str(record["text"]))
    elif "tool" in record and "decision" in record:
        parts.append(
            f"{record.get('tool')} {record.get('decision')} {record.get('reason', '')}".strip()
        )
    elif "tool" in record:
        args_text = json.dumps(record.get("args", {}), ensure_ascii=False)
        parts.append(
            f"{record['tool']}({args_text}) ok={record.get('ok')} ms={record.get('ms')}"
        )
    elif "rule" in record:
        parts.append(f"rule={record['rule']}")
    elif "ticket_id" in record:
        parts.append(f"ticket={record['ticket_id']}")
    elif "where" in record or "error" in record:
        detail = f"{record.get('where', '')} {record.get('error', '')}".strip()
        if detail:
            parts.append(detail)
    return " ".join(part for part in parts if part)


def command_logs(last: int | None = None, log_path: str | None = None) -> None:
    """Print the log summary, or the last N lines in an easy-to-read form."""
    path = log_path or DEFAULT_LOG_PATH
    if last is None:
        summary = summarize_logs(path)
        for key in (
            "messages_in",
            "messages_out",
            "tool_calls",
            "tool_errors",
            "blocked",
            "refunds_approved",
            "refunds_rejected",
            "errors",
        ):
            print(f"{key}: {summary[key]}")
        return
    target = Path(path)
    if not target.exists():
        print("No log entries.")
        return
    lines = [
        line
        for line in target.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    recent = lines[-last:] if last > 0 else []
    if not recent:
        print("No log entries.")
        return
    for line in recent:
        print(_format_log_line(line))


def command_triage(message: str, model=None):
    """Classify one customer message and print its triage fields as JSON."""
    if model is None:
        model = get_model()
    result = triage_message(message, model)
    print(json.dumps(result.model_dump(), ensure_ascii=False, indent=2))
    return result


def run_staff(argv: list[str], db_path: str | None = None) -> int:
    """Run staff ticket commands against the persistent SQLite desk."""
    parser = argparse.ArgumentParser(prog="copilot.cli staff")
    sub = parser.add_subparsers(dest="action", required=True)
    sub.add_parser("tickets")
    ticket = sub.add_parser("ticket")
    ticket.add_argument("ticket_id")
    reply = sub.add_parser("reply")
    reply.add_argument("ticket_id")
    reply.add_argument("message")
    status = sub.add_parser("status")
    status.add_argument("ticket_id")
    status.add_argument("status")
    approve = sub.add_parser("approve")
    approve.add_argument("ticket_id")
    approve.add_argument("claim_id", type=int, nargs="?")
    reject = sub.add_parser("reject")
    reject.add_argument("ticket_id")
    reject.add_argument("reason")
    reject.add_argument("claim_id", type=int, nargs="?")
    args = parser.parse_args(argv)
    db_path = db_path or _env().get("DB_PATH", "db/quickbasket.db")
    desk = TicketDesk(db_path, log_path=DEFAULT_LOG_PATH)
    if args.action == "tickets":
        for item in desk.open_tickets():
            print(f"{item['ticket_id']} [{item['priority']}] {item['status']} {item['summary']}")
        return 0
    if args.action == "ticket":
        item = desk.get(args.ticket_id)
        print(json.dumps(item, ensure_ascii=False, indent=2))
        return 0 if item else 1
    if args.action == "reply":
        result = desk.reply(args.ticket_id, args.message)
    elif args.action == "status":
        result = desk.set_status(args.ticket_id, args.status)
    elif args.action == "approve":
        result = approve_refund_ticket(desk, Store(db_path=db_path), args.ticket_id, args.claim_id)
    else:
        result = reject_refund_ticket(desk, args.ticket_id, args.reason, args.claim_id)
    print(json.dumps(result, ensure_ascii=False))
    return 0 if result.get("ok") else 1


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="copilot.cli")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("chat", help="staff terminal chat")
    sub.add_parser("rebuild-index", help="refresh the Pinecone help documents")
    logs_parser = sub.add_parser("logs", help="show the summary or recent log lines")
    logs_parser.add_argument("--last", type=int, default=None)
    triage_parser = sub.add_parser("triage", help="classify one customer message")
    triage_parser.add_argument("message")
    staff_parser = sub.add_parser("staff", help="manage customer tickets")
    staff_parser.add_argument("staff_args", nargs=argparse.REMAINDER)
    args = parser.parse_args(argv)
    if args.command == "chat":
        run_chat()
    elif args.command == "rebuild-index":
        with get_pinecone_index() as index:
            totals = build_index(index)
        print(f"Indexed {totals['pages']} pages, {totals['chunks']} chunks.")
    elif args.command == "logs":
        command_logs(args.last)
    elif args.command == "triage":
        command_triage(args.message)
    elif args.command == "staff":
        return run_staff(args.staff_args)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
