---
type: process
title: Refund approval
description: Eligibility check, explicit staff decision, and backend recheck
status: verified
verified: "2026-12-19; branch bonus/frontend; base 2b2ccc0"
consumes: [../objects/runtime/store.md, ../objects/runtime/guardrails.md, ../objects/interfaces/http-api.md]
produces: [../objects/runtime/store.md, ../objects/runtime/logs.md]
---

# Refund approval

A refund request pauses at a human approval boundary, then the store rechecks
eligibility before recording any payment.

## Input → Movement → Output

Input is an eligible item request from a customer. The agent requests approval;
staff approves or rejects with a reason; the Store validates again. Output is
an issued refund or a rejection, with events logged.

## Why this shape

Approval does not replace business validation: staff permission and backend
eligibility are independent checks.

## Steps

1. The agent routes `issue_refund` through human-in-the-loop middleware
   (`../../copilot/agent.py:164`, `../../copilot/agent.py:495`).
2. API `POST /approve` resumes only a pending thread and creates explicit
   approve/reject decisions (`../../copilot/api.py:220`).
3. CLI handles the same interrupt with a staff prompt
   (`../../copilot/cli.py:37`, `../../copilot/cli.py:59`).
4. Store rechecks all refund rules while issuing and records only an eligible
   refund (`../../copilot/store.py:161`, `../../copilot/store.py:216`).
5. Agent middleware logs the decision and tool call
   (`../../copilot/agent.py:260`).

## If you change this

- **Hits:** store/guardrail/API tests, refund queue UI, specs for store tools,
  guardrails, backend, and frontend.
- **Does not hit:** order lookup display unless its fields or masking change.

## Surfaces

| Surface | Role |
|---|---|
| Agent | Requests the protected refund action |
| Staff API/CLI | Captures approval or rejection and reason |
| Store | Rechecks eligibility and records paid refunds |
| Logs | Records decision and operation |

## See

- Objects: [Store](../objects/runtime/store.md),
  [Guardrails](../objects/runtime/guardrails.md),
  [HTTP API](../objects/interfaces/http-api.md)
- Source: [copilot/store.py](../../copilot/store.py)
