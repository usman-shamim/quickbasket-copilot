---
type: object
title: Logs
description: JSONL event writer, privacy redaction, and summary counts
cluster: runtime
universe: live
status: verified
verified: "2026-12-19; branch bonus/frontend; base 2b2ccc0"
entity: copilot.logs
---

# Logs

The logging module writes privacy-filtered JSON Lines and derives a fixed
summary used by the API and CLI.

## Why this shape

One logging boundary keeps event format, masking, secret redaction, and counts
consistent across agent entry points.

## Shape

- `log_event` redacts PII and API-key-shaped secrets before writing records.
- `summarize_logs` returns the contract's fixed event counters and handles a
  missing log file.
- Runtime chat logs and evaluation logs use separate paths.

Citations: `../../../copilot/logs.py:25`, `../../../copilot/logs.py:43`,
`../../../copilot/logs.py:68`, `../../../evals/run_evals.py:25`,
`../../../TECH-REQUIREMENTS.md:153`.

## Connected to

- **owns:** log serialization, redaction, and summary calculations.
- **owned-by:** agent middleware and API/CLI readers.
- **joins:** support-agent, guardrails, quality checks.
- **looks-like-but-is-not:** `logs/` files are runtime outputs, not source or
  feature specifications.

## If you change this

- **Hits:** log tests, API summary output, CLI log output, and privacy guarantees.
- **Does not hit:** store rules unless a store event contract changes.

## Surfaces

| Surface | Role |
|---|---|
| Agent middleware | Writes chat, tool, approval, and error events |
| API/CLI | Reads summaries or recent lines |
| Evaluations | Writes to a separate evaluation log |

## See

- Source: [copilot/logs.py](../../../copilot/logs.py)
- Tests: [tests/test_logs.py](../../../tests/test_logs.py)
- Process: [evaluation-run.md](../../processes/evaluation-run.md)
