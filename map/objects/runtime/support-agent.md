---
type: object
title: Support agent
description: LangChain agent, business tools, middleware, and per-run limits
cluster: runtime
universe: live
status: verified
verified: "2026-12-19; branch bonus/frontend; base 2b2ccc0"
entity: copilot.agent.build_agent
---

# Support agent

The QuickBasket support copilot is a LangChain agent built from the injected
model and a store.

## Why this shape

Tool access and conversation behavior are centralized so the API and CLI share
the same support rules without owning separate business logic.

## Shape

- `TOOL_NAMES` and `_build_tools` expose order lookup, product search, refund
  checking/issuance, and ticket creation.
- `build_agent` combines the supplied model, store, checkpointer, middleware,
  system prompt, and tools.
- Middleware orders logging, polite call-limit handling, input checks, refund
  approval, limits, leak checks, and PII masking.

Citations: `../../../copilot/agent.py:20`, `../../../copilot/agent.py:164`,
`../../../copilot/agent.py:481`, `../../../copilot/agent.py:491`,
`../../../copilot/agent.py:512`.

## Connected to

- **owns:** model-turn orchestration and tool selection.
- **owned-by:** API workspace or terminal chat.
- **joins:** `store.md`, `guardrails.md`, `settings.md`, `logs.md`.
- **looks-like-but-is-not:** the API workspace owns HTTP thread state; the agent
  owns behavior for a turn.

## If you change this

- **Hits:** guardrail and agent tests, API/CLI turns, evaluation behavior, and
  log events.
- **Does not hit:** store refund eligibility; that remains enforced in
  `store.md`.

## Surfaces

| Surface | Role |
|---|---|
| HTTP API and CLI | Build and invoke the agent |
| Store | Read business data and perform guarded operations |
| Tests and evals | Verify behavior with fakes or the configured model |

## See

- Source: [copilot/agent.py](../../../copilot/agent.py)
- Tests: [tests/test_agent.py](../../../tests/test_agent.py)
- Guardrails: [guardrails.md](guardrails.md)
- Process: [chat-turn.md](../../processes/chat-turn.md)
