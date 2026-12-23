---
type: object
title: Model settings
description: Loads chat model, Pinecone, store date, and rate-limit settings
cluster: runtime
universe: live
status: verified
verified: "2026-12-22, phase2/customer-assistant worktree"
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
- `get_vector_client` reads `PINECONE_API_KEY`. `get_pinecone_index` opens the
  configured `PINECONE_INDEX`. Run `uv run python -m copilot.config pinecone`
  for a read-only check that reports index dimensions and vector count.

Citations: `../../../copilot/config.py:15`, `../../../copilot/config.py:20`,
`../../../copilot/config.py:26`, `../../../copilot/config.py:39`,
`../../../copilot/config.py:44`, `../../../copilot/config.py:65`, `../../../copilot/config.py:108`,
`../../../TECH-REQUIREMENTS-PHASE-2.md:13`, `../../../TECH-REQUIREMENTS-PHASE-2.md:14`.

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
- Settings contract: [TECH-REQUIREMENTS-PHASE-2.md](../../../TECH-REQUIREMENTS-PHASE-2.md)
- Process: [chat-turn.md](../../processes/chat-turn.md)
