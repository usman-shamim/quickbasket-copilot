"""Logging tests for L1 to L8."""

from __future__ import annotations

import json
from datetime import datetime

from copilot import cli
from copilot.logs import SUMMARY_KEYS, log_event, summarize_logs


def read_lines(path):
    return [
        json.loads(line)
        for line in path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]


def test_L1a_log_event_writes_one_json_line_and_makes_folder(tmp_path):
    path = tmp_path / "nested" / "logs" / "copilot.jsonl"
    record = log_event(path, "message_in", thread_id="t1", text="Hello", chars=5)
    lines = path.read_text(encoding="utf-8").splitlines()
    assert len(lines) == 1
    parsed = json.loads(lines[0])
    assert parsed == record
    assert parsed["event"] == "message_in"


def test_L2a_line_has_time_level_event_thread_id(tmp_path):
    path = tmp_path / "copilot.jsonl"
    record = log_event(path, "message_in", thread_id="chat-1", text="Hi", chars=2)
    assert record["level"] == "INFO"
    assert record["thread_id"] == "chat-1"
    datetime.fromisoformat(record["time"])
    parsed = json.loads(path.read_text(encoding="utf-8").strip())
    for key in ("time", "level", "event", "thread_id"):
        assert key in parsed


def test_L3a_event_levels_follow_table(tmp_path):
    path = tmp_path / "copilot.jsonl"
    cases = [
        ("message_in", "INFO"),
        ("message_out", "INFO"),
        ("tool_call", "INFO"),
        ("approval", "INFO"),
        ("guardrail_blocked", "WARNING"),
        ("prompt_leak_blocked", "WARNING"),
        ("chat_flagged", "WARNING"),
        ("error", "ERROR"),
    ]
    for event, level in cases:
        log_event(path, event, level=level, thread_id="t1")
    records = read_lines(path)
    assert [(r["event"], r["level"]) for r in records] == cases


def test_L4a_pii_masked_in_text_dict_and_list(tmp_path):
    path = tmp_path / "copilot.jsonl"
    record = log_event(
        path,
        "tool_call",
        thread_id="t1",
        tool="get_order",
        args={
            "order_id": "QB-1001",
            "note": "Call 0300-1234567",
            "nested": ["email a@example.com", {"cnic": "12345-1234567-1"}],
            "card": "4111 1111 1111 1111",
        },
        ok=True,
        ms=2,
    )
    assert record["args"]["order_id"] == "QB-1001"
    assert record["args"]["note"] == "Call [PHONE]"
    assert record["args"]["nested"][0] == "email [EMAIL]"
    assert record["args"]["nested"][1]["cnic"] == "[CNIC]"
    assert record["args"]["card"] == "[CARD]"
    line = path.read_text(encoding="utf-8")
    assert "0300-1234567" not in line
    assert "a@example.com" not in line


def test_L4b_text_cut_to_500_and_api_key_never_logged(tmp_path, monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "sk-test-secret-key-12345")
    path = tmp_path / "copilot.jsonl"
    long_text = "x" * 700 + " key sk-test-secret-key-12345"
    record = log_event(path, "message_in", thread_id="t1", text=long_text, chars=len(long_text))
    assert len(record["text"]) <= 500
    line = path.read_text(encoding="utf-8")
    assert "sk-test-secret-key-12345" not in line
    assert "sk-test" not in line


def test_L5a_tool_call_line_has_tool_args_ok_ms(tmp_path):
    path = tmp_path / "copilot.jsonl"
    record = log_event(
        path,
        "tool_call",
        thread_id="t1",
        tool="find_products",
        args={"query": "rice"},
        ok=True,
        ms=4.2,
    )
    assert record["tool"] == "find_products"
    assert record["args"] == {"query": "rice"}
    assert record["ok"] is True
    assert record["ms"] == 4.2


def test_L7a_summary_counts_all_fields(tmp_path):
    path = tmp_path / "copilot.jsonl"
    log_event(path, "message_in", thread_id="t1", text="one", chars=3)
    log_event(path, "message_in", thread_id="t1", text="two", chars=3)
    log_event(path, "message_out", thread_id="t1", text="reply one")
    log_event(path, "message_out", thread_id="t1", text="reply two")
    log_event(path, "tool_call", thread_id="t1", tool="get_order", args={}, ok=True, ms=1)
    log_event(path, "tool_call", thread_id="t1", tool="get_order", args={}, ok=False, ms=2)
    log_event(path, "guardrail_blocked", level="WARNING", thread_id="t1", rule="empty", text="")
    log_event(path, "prompt_leak_blocked", level="WARNING", thread_id="t1")
    log_event(
        path,
        "approval",
        thread_id="t1",
        tool="issue_refund",
        decision="approve",
        reason="ok",
    )
    log_event(
        path,
        "approval",
        thread_id="t1",
        tool="issue_refund",
        decision="auto",
        reason="auto",
    )
    log_event(
        path,
        "approval",
        thread_id="t1",
        tool="issue_refund",
        decision="reject",
        reason="no",
    )
    log_event(path, "error", level="ERROR", thread_id="t1", where="tool:get_order", error="boom")
    summary = summarize_logs(path)
    assert set(summary) == set(SUMMARY_KEYS)
    assert summary == {
        "messages_in": 2,
        "messages_out": 2,
        "tool_calls": 2,
        "tool_errors": 1,
        "blocked": 2,
        "refunds_approved": 2,
        "refunds_rejected": 1,
        "errors": 1,
    }


def test_L7b_missing_log_file_gives_zeros(tmp_path):
    summary = summarize_logs(tmp_path / "does-not-exist.jsonl")
    assert summary == {key: 0 for key in SUMMARY_KEYS}


def test_L8a_cli_logs_summary_and_last_lines(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    path = tmp_path / "logs" / "copilot.jsonl"
    log_event(path, "message_in", thread_id="t1", text="first message", chars=13)
    log_event(path, "message_out", thread_id="t1", text="second message")
    log_event(
        path,
        "guardrail_blocked",
        level="WARNING",
        thread_id="t1",
        rule="jailbreak",
        text="third blocked",
    )
    assert cli.main(["logs"]) == 0
    summary_out = capsys.readouterr().out
    assert "messages_in: 1" in summary_out
    assert "messages_out: 1" in summary_out
    assert "blocked: 1" in summary_out
    cli.DEFAULT_LOG_PATH = "logs/copilot.jsonl"
    assert cli.main(["logs", "--last", "2"]) == 0
    last_out = capsys.readouterr().out
    assert "second message" in last_out
    assert "third blocked" in last_out
    assert "first message" not in last_out
    assert "WARNING" in last_out
