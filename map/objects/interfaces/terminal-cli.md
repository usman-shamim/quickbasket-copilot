---
type: object
title: Terminal CLI
description: Staff chat, log summaries, and ticket triage commands
cluster: interfaces
universe: live
status: verified
verified: "2026-12-19; branch bonus/frontend; base 2b2ccc0"
entity: copilot.cli.main
---

# Terminal CLI

The terminal CLI exposes staff chat, approval prompts, log views, and triage
without duplicating agent or store rules.

## Why this shape

The CLI is a thin interface over the same injected model, store, agent, and
triage functions used elsewhere.

## Shape

- `run_chat` creates a thread and routes turns through `build_agent`.
- `_run_turn` handles human approval interrupts.
- `command_logs` renders the log summary or recent records.
- `command_triage` invokes the structured triage module.

Citations: `../../../copilot/cli.py:59`, `../../../copilot/cli.py:117`,
`../../../copilot/cli.py:205`, `../../../copilot/cli.py:239`,
`../../../copilot/cli.py:248`.

## Connected to

- **owns:** terminal interaction and CLI argument parsing.
- **owned-by:** Python module invocation.
- **joins:** support-agent, store, settings, logs, triage.
- **looks-like-but-is-not:** it is not the browser UI; both are separate
  interfaces over shared backend logic.

## If you change this

- **Hits:** CLI and guardrail tests, README commands, and terminal-user behavior.
- **Does not hit:** HTTP routing or browser layout.

## Surfaces

| Surface | Role |
|---|---|
| Staff terminal | Chat, decisions, log reading, triage |
| Agent/Store | Shared runtime behavior |
| Tests | Simulate input/output to verify CLI flows |

## See

- Source: [copilot/cli.py](../../../copilot/cli.py)
- Tests: [tests/test_agent.py](../../../tests/test_agent.py)
- Process: [chat-turn.md](../../processes/chat-turn.md)
