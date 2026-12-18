"""Terminal commands for the QuickBasket copilot."""

from __future__ import annotations

import argparse
import json
import uuid
from pathlib import Path
from typing import Any, Callable

from copilot.agent import build_agent
from copilot.config import get_model
from copilot.logs import summarize_logs
from copilot.store import Store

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


def run_chat(
    model=None,
    store=None,
    log_path: str | None = None,
    input_func: Callable[[str], str] | None = None,
    output_func: Callable[[str], Any] = print,
) -> None:
    """Run the staff terminal chat with `new` and `exit` commands."""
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
        result = agent.invoke(
            {"messages": [{"role": "user", "content": line}]},
            config=config,
        )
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


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="copilot.cli")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("chat", help="staff terminal chat")
    logs_parser = sub.add_parser("logs", help="show the summary or recent log lines")
    logs_parser.add_argument("--last", type=int, default=None)
    args = parser.parse_args(argv)
    if args.command == "chat":
        run_chat()
    elif args.command == "logs":
        command_logs(args.last)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
