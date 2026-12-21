---
type: object
title: HTTP API
description: FastAPI workspace, chat/approval endpoints, and desk data reads
cluster: interfaces
universe: live
status: verified
verified: "2026-12-19; branch bonus/frontend; base 2b2ccc0"
entity: copilot.api.create_app
---

# HTTP API

The FastAPI application gives browser clients isolated chat workspaces and
read/decision endpoints backed by the Python agent and store.

## Why this shape

The browser owns presentation state only; the API keeps thread-scoped pending
approvals and delegates business decisions to backend modules.

## Shape

- `create_app` constructs a per-app `_Workspace`.
- `POST /chat` invokes the agent; `POST /approve` resumes a pending thread.
- Read endpoints expose pending approvals, refunds, tickets, and log summary.
- Public values are PII-masked before they leave the API.

Citations: `../../../copilot/api.py:90`, `../../../copilot/api.py:120`,
`../../../copilot/api.py:188`, `../../../copilot/api.py:208`,
`../../../copilot/api.py:220`, `../../../copilot/api.py:267`,
`../../../copilot/api.py:279`.

## Connected to

- **owns:** HTTP boundary and per-app workspace state.
- **owned-by:** FastAPI/uvicorn process.
- **joins:** agent, store, logs, browser API client.
- **looks-like-but-is-not:** `/pending_approvals` is a data endpoint, not a
  dedicated health endpoint.

## If you change this

- **Hits:** API tests, frontend API calls, CORS behavior, and backend/frontend
  specs.
- **Does not hit:** CLI chat behavior unless shared agent or store behavior changes.

## Surfaces

| Surface | Role |
|---|---|
| Staff frontend | Sends chat/decisions and reads desk data |
| Agent and Store | Execute the API's application behavior |
| Tests | Exercise endpoints with fake models |

## See

- Source: [copilot/api.py](../../../copilot/api.py)
- Tests: [tests/test_api.py](../../../tests/test_api.py)
- Frontend: [staff-frontend.md](staff-frontend.md)
- Processes: [chat-turn.md](../../processes/chat-turn.md), [refund-approval.md](../../processes/refund-approval.md)
