---
type: object
title: Model settings
description: Loads model, API key, date, and rate-limit settings from environment
cluster: runtime
universe: live
status: verified
verified: "2026-12-19; branch bonus/frontend; base 2b2ccc0"
entity: copilot.config.get_model
---

# Model settings

`copilot.config` loads environment-backed settings and creates the configured
chat model.

## Why this shape

The model is constructed in one allowed configuration module and passed into
the agent, keeping secrets out of business modules and tests.

## Shape

- `_env` loads `.env` without printing its values.
- `get_model` requires `MODEL` and `OPENAI_API_KEY`, then configures retries and
  the request rate limiter.
- `store_today` provides the store date; module execution makes one real model
  call for a credential check.

Citations: `../../../copilot/config.py:12`, `../../../copilot/config.py:17`,
`../../../copilot/config.py:23`, `../../../copilot/config.py:66`,
`../../../TECH-REQUIREMENTS.md:16`, `../../../TECH-REQUIREMENTS.md:17`.

## Connected to

- **owns:** model creation and environment setting validation.
- **owned-by:** CLI, API's lazy workspace, triage, and eval runner.
- **joins:** agent, project toolchain, `.env.example`.
- **looks-like-but-is-not:** `.env` is a local secret file, not a checked-in
  configuration source.

## If you change this

- **Hits:** setup tests, model-backed CLI/API calls, and eval execution.
- **Does not hit:** order/refund data rules.

## Surfaces

| Surface | Role |
|---|---|
| CLI/API/evals | Request the configured model |
| `.env` | Supplies local values; never read into this map |
| Tests | Replace environment values and use fake models |

## See

- Source: [copilot/config.py](../../../copilot/config.py)
- Settings contract: [TECH-REQUIREMENTS.md](../../../TECH-REQUIREMENTS.md)
- Process: [chat-turn.md](../../processes/chat-turn.md)
