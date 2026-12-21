---
type: object
title: Ticket triage
description: Structured ticket classification with deterministic priority rules
cluster: runtime
universe: live
status: verified
verified: "2026-12-19; branch bonus/frontend; base 2b2ccc0"
entity: copilot.triage.triage_message
---

# Ticket triage

Ticket triage combines a model-produced structured classification with
deterministic Python priority and order-ID rules.

## Why this shape

The model handles language understanding, while important priority adjustments
remain explicit and testable in Python.

## Shape

- `TicketTriage` defines the validated output.
- `triage_message` obtains one structured model result and applies the
  deterministic rules.
- The CLI exposes the triage operation.

Citations: `../../../copilot/triage.py:25`, `../../../copilot/triage.py:93`,
`../../../copilot/triage.py:119`, `../../../copilot/cli.py:239`.

## Connected to

- **owns:** triage schema and post-model priority rules.
- **owned-by:** CLI command or eval triage check.
- **joins:** model settings, safety checks, tests/evals.
- **looks-like-but-is-not:** support chat ticket creation is a separate agent
  tool and does not use this classifier.

## If you change this

- **Hits:** triage tests, CLI output, and eval category scores.
- **Does not hit:** support-agent chat routing unless the shared model contract
  changes.

## Surfaces

| Surface | Role |
|---|---|
| CLI | Requests a triage result |
| Eval runner | Measures category predictions |
| Tests | Verify schema, input checks, and deterministic rules |

## See

- Source: [copilot/triage.py](../../../copilot/triage.py)
- CLI: [copilot/cli.py](../../../copilot/cli.py)
- Tests: [tests/test_triage.py](../../../tests/test_triage.py)
- Process: [ticket-triage.md](../../processes/ticket-triage.md)
