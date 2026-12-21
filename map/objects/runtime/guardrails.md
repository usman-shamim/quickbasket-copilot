---
type: object
title: Guardrails
description: Input checks, PII masking, leak checks, approvals, and call limits
cluster: runtime
universe: live
status: verified
verified: "2026-12-19; branch bonus/frontend; base 2b2ccc0"
entity: copilot.safety and copilot.agent middleware
---

# Guardrails

Guardrails validate and mask customer input/output and constrain sensitive
agent operations.

## Why this shape

Safety checks are placed around the model and money-moving tools so untrusted
customer data cannot grant permission or bypass Python refund rules.

## Shape

- `check_input` blocks empty, oversized, and jailbreak messages; `mask_pii`
  masks personal data.
- Agent middleware checks inputs, masks model traffic, checks for a protected
  reference leak, and routes `issue_refund` through staff approval.
- Model and refund-tool call limits are configured when the agent is built.

Citations: `../../../copilot/safety.py:47`, `../../../copilot/safety.py:58`,
`../../../copilot/agent.py:397`, `../../../copilot/agent.py:426`,
`../../../copilot/agent.py:444`, `../../../copilot/agent.py:481`,
`../../../TECH-REQUIREMENTS.md:177`.

## Connected to

- **owns:** the safety middleware and input/output checks.
- **owned-by:** the support agent turn.
- **joins:** logs, store refund checks, API/CLI approval surfaces.
- **looks-like-but-is-not:** a prompt instruction is not an enforcement point;
  money rules are rechecked in `store.md`.

## If you change this

- **Hits:** guardrail tests, agent/API behavior, logs, and attack evaluations.
- **Does not hit:** visual-only frontend styling unless control affordances or
  approval states change.

## Surfaces

| Surface | Role |
|---|---|
| Agent middleware | Enforce input, privacy, leak, and approval rules |
| Store | Recheck refund eligibility in code |
| Tests and evals | Exercise blocked, masked, approved, and rejected cases |

## See

- Source: [copilot/safety.py](../../../copilot/safety.py)
- Middleware: [copilot/agent.py](../../../copilot/agent.py)
- Tests: [tests/test_guardrails.py](../../../tests/test_guardrails.py)
- Process: [refund-approval.md](../../processes/refund-approval.md)
