---
type: object
title: Staff HTTP API
description: FastAPI staff workspace, chat/approval endpoints, and desk data reads
cluster: interfaces
universe: live
status: verified
verified: "2026-12-22; phase2/customer-assistant worktree"
entity: copilot.api.create_staff_app
---

# Staff HTTP API

The staff FastAPI application gives the React desk isolated chat workspaces
and read/decision endpoints backed by the Python agent and store. Customer
web/API behavior is documented separately in [Customer web chat and API](customer-web.md).

## Why this shape

The browser owns presentation state only; the API keeps thread-scoped pending
approvals and delegates business decisions to backend modules.

## Shape

- `create_staff_app` constructs a per-app `_Workspace`.
- `copilot.api:app` exposes the staff app; `POST /chat` invokes the agent and
  `POST /approve` resumes a pending thread.
- Read endpoints expose pending approvals, refunds, tickets, and log summary.
- Public values are PII-masked before they leave the API.

Citations: `../../../copilot/api.py:210`, `../../../copilot/api.py:224`,
`../../../copilot/api.py:237`, `../../../copilot/api.py:279`,
`../../../copilot/api.py:506`.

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
| `create_app` | Serves the separate customer web/API surface |
| Agent and Store | Execute the staff API's application behavior |
| Tests | Exercise endpoints with fake models |

## See

- Source: [copilot/api.py](../../../copilot/api.py)
- Tests: [tests/test_api.py](../../../tests/test_api.py)
- Frontend: [staff-frontend.md](staff-frontend.md)
- Processes: [chat-turn.md](../../processes/chat-turn.md), [refund-approval.md](../../processes/refund-approval.md)
