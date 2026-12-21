---
type: process
title: Ticket triage
description: Message to structured category, priority, language, and summary
status: verified
verified: "2026-12-19; branch bonus/frontend; base 2b2ccc0"
consumes: [../objects/runtime/ticket-triage.md, ../objects/runtime/settings.md]
produces: [../objects/interfaces/terminal-cli.md]
---

# Ticket triage

The CLI sends a message through model-based classification and deterministic
post-processing, then prints structured JSON.

## Input → Movement → Output

Input is a support message. The triage module obtains a schema-constrained model
result, applies safety and priority rules, and the CLI serializes it. Output is
a `TicketTriage` result.

## Why this shape

Keeping priority adjustments in Python makes deterministic policy overrides
testable without relying on prompt wording.

## Steps

1. CLI `command_triage` obtains the model and calls `triage_message`
   (`../../copilot/cli.py:239`).
2. `triage_message` obtains structured output and applies priority rules
   (`../../copilot/triage.py:93`, `../../copilot/triage.py:119`).
3. CLI prints the result as JSON (`../../copilot/cli.py:239`).

## If you change this

- **Hits:** triage schema/rules, CLI output, triage tests, and eval category scores.
- **Does not hit:** refund approval unless shared safety or model configuration
  changes.

## Surfaces

| Surface | Role |
|---|---|
| CLI | Accepts the message and prints classification |
| Model | Supplies structured classification |
| Python rules | Enforce deterministic overrides |

## See

- Objects: [Ticket triage](../objects/runtime/ticket-triage.md),
  [Model settings](../objects/runtime/settings.md)
- Source: [copilot/triage.py](../../copilot/triage.py)
