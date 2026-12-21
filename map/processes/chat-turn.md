---
type: process
title: Chat turn
description: Customer message through API or CLI, agent, tools, and logged reply
status: verified
verified: "2026-12-19; branch bonus/frontend; base 2b2ccc0"
consumes: [../objects/interfaces/http-api.md, ../objects/interfaces/terminal-cli.md, ../objects/runtime/support-agent.md]
produces: [../objects/runtime/logs.md, ../objects/runtime/store.md]
---

# Chat turn

A chat turn routes a customer message through shared agent behavior and returns
a reply or a staff approval request.

## Input → Movement → Output

Input is a message and thread ID from the HTTP API or terminal. The agent checks
the input, invokes the model/tools as allowed, and logs events. Output is a
reply, or an interrupt for staff approval.

## Why this shape

The API and CLI share one agent implementation so safety behavior and business
tools do not drift between interfaces.

## Steps

1. API validates the thread ID and invokes the workspace agent, or CLI invokes
   the same agent with its own thread configuration
   (`../../copilot/api.py:208`, `../../copilot/cli.py:117`).
2. Agent middleware checks input and applies privacy, leak, approval, logging,
   and call-limit behavior (`../../copilot/agent.py:397`,
   `../../copilot/agent.py:481`, `../../copilot/agent.py:491`).
3. Agent tools read or mutate the store when selected
   (`../../copilot/agent.py:164`).
4. API/CLI returns the reply; logging middleware records events
   (`../../copilot/api.py:147`, `../../copilot/agent.py:260`).

## If you change this

- **Hits:** support-agent, API/CLI surfaces, relevant guardrail/agent/API tests,
  and logs.
- **Does not hit:** frontend CSS when the HTTP contract is unchanged.

## Surfaces

| Surface | Role |
|---|---|
| API/CLI | Accepts and displays each turn |
| Agent | Orchestrates checks, model, tools, and response |
| Store/logs | Supplies data and records actions |

## See

- Objects: [Support agent](../objects/runtime/support-agent.md),
  [HTTP API](../objects/interfaces/http-api.md),
  [Terminal CLI](../objects/interfaces/terminal-cli.md)
- Source: [copilot/agent.py](../../copilot/agent.py)
