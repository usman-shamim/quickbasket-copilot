---
type: process
title: Evaluation run
description: Runs support cases and attacks against the configured live model
status: verified
verified: "2026-12-19; branch bonus/frontend; base 2b2ccc0"
consumes: [../objects/reference-and-quality/quality-checks.md, ../objects/runtime/support-agent.md, ../objects/runtime/ticket-triage.md]
produces: [../objects/reference-and-quality/quality-checks.md, ../objects/runtime/logs.md]
---

# Evaluation run

The eval runner runs support and attack cases against the real configured model,
then writes scores and a separate evaluation log.

## Input → Movement → Output

Input is the cases and attacks JSONL files plus model settings. The runner
creates a fresh Store and agent per case, rejects pending refunds, and checks
tool/triage/safety outcomes. Output is updated results Markdown and eval logs.

## Why this shape

Evaluation is separate from tests because it spends model quota and observes
provider behavior; unit tests remain fake-backed and network-free.

## Steps

1. Load cases and attacks and build the real model
   (`../../evals/run_evals.py:22`, `../../evals/run_evals.py:23`,
   `../../evals/run_evals.py:262`).
2. Run support/triage cases and attack cases with isolated stores
   (`../../evals/run_evals.py:127`, `../../evals/run_evals.py:168`).
3. Reject approval interrupts and write results plus a separate eval log
   (`../../evals/run_evals.py:89`, `../../evals/run_evals.py:25`,
   `../../evals/run_evals.py:262`).

## If you change this

- **Hits:** eval inputs/runner/results and any runtime behavior the cases exercise.
- **Does not hit:** normal CLI/API startup unless model or shared agent behavior changes.

## Surfaces

| Surface | Role |
|---|---|
| Eval operator | Starts a quota-using evaluation |
| Model provider | Executes real model calls |
| Results/logs | Store run-specific scores and events |

## See

- Objects: [Quality checks](../objects/reference-and-quality/quality-checks.md),
  [Support agent](../objects/runtime/support-agent.md),
  [Ticket triage](../objects/runtime/ticket-triage.md)
- Source: [evals/run_evals.py](../../evals/run_evals.py)
