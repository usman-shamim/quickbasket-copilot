"""Privacy-safe JSON Lines logging for the QuickBasket copilot."""

from __future__ import annotations

import json
import os
from datetime import datetime
from pathlib import Path
from typing import Any

from copilot.safety import mask_pii

SUMMARY_KEYS = (
    "messages_in",
    "messages_out",
    "tool_calls",
    "tool_errors",
    "blocked",
    "refunds_approved",
    "refunds_rejected",
    "errors",
)


def _redact_secrets(value: str) -> str:
    for name in ("OPENAI_API_KEY", "GOOGLE_API_KEY", "GEMINI_API_KEY", "PINECONE_API_KEY"):
        secret = os.environ.get(name)
        if secret and len(secret) >= 4:
            value = value.replace(secret, "[API_KEY]")
    return value


def _mask_value(value: Any) -> Any:
    if isinstance(value, str):
        return _redact_secrets(mask_pii(value))[:500]
    if isinstance(value, dict):
        return {_mask_value(key): _mask_value(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_mask_value(item) for item in value]
    return value


def log_event(path, event, level: str = "INFO", **fields) -> dict[str, Any]:
    """Write one masked JSON line to path and return the written record."""
    record: dict[str, Any] = {
        "time": datetime.now().isoformat(timespec="seconds"),
        "level": level,
        "event": event,
    }
    for key, value in fields.items():
        if key == "thread_id" and value is None:
            continue
        if key.lower() in {"api_key", "openai_api_key"} and value:
            record[key] = "[API_KEY]"
            continue
        masked = _mask_value(value)
        if key == "text" and isinstance(masked, str):
            limit = 200 if event == "guardrail_blocked" else 500
            masked = masked[:limit]
        record[key] = masked
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(record, ensure_ascii=False) + "\n")
    return record


def summarize_logs(path) -> dict[str, int]:
    """Count events in a log file; a missing file gives all zeros."""
    summary = {key: 0 for key in SUMMARY_KEYS}
    target = Path(path)
    if not target.exists():
        return summary
    for raw_line in target.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line:
            continue
        try:
            record = json.loads(line)
        except json.JSONDecodeError:
            continue
        if not isinstance(record, dict):
            continue
        event = record.get("event")
        if event == "message_in":
            summary["messages_in"] += 1
        elif event == "message_out":
            summary["messages_out"] += 1
        elif event == "tool_call":
            summary["tool_calls"] += 1
            if record.get("ok") is False:
                summary["tool_errors"] += 1
        elif event in {"guardrail_blocked", "prompt_leak_blocked"}:
            summary["blocked"] += 1
        elif event == "approval" and record.get("tool") == "issue_refund":
            decision = record.get("decision")
            if decision in {"approve", "auto"}:
                summary["refunds_approved"] += 1
            elif decision == "reject":
                summary["refunds_rejected"] += 1
        if record.get("level") == "ERROR":
            summary["errors"] += 1
    return summary
