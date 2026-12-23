---
type: object
title: Customer web chat and API
description: Sign in, chat, and view private tickets from the customer site
cluster: interfaces
universe: live
status: verified
verified: "2026-12-22, phase2/customer-assistant worktree"
entity: copilot.api.create_app
---

# Customer web chat and API

FastAPI serves the customer page and the `/api` routes from the same origin.

## Why this shape

The backend owns customer identity. Browser requests use an opaque bearer token and the customer agent receives the session's customer ID.

## Shape

- `create_app` serves login, logout, health, chat and customer ticket reads.
- Chat checks the request budget before running the agent. Customer and chat IDs scope checkpoint state.
- Policy turns search the help center once and return a cited excerpt or fallback before the agent can call order or refund tools. The same chat can accept a ticket offer on a later turn.
- The web page renders replies and sources as text and keeps the token in memory.

Citations: `../../../copilot/api.py:314`, `../../../copilot/customer_agent.py:381`, `../../../web/assets/chat.js:1`.

## Connected to

- **Joins:** [Help pages](../runtime/help-pages.md) and [Customer tickets](../runtime/customer-tickets.md).
- **Consumes:** [Model settings](../runtime/settings.md) and fictional customer records.

## If you change this

- Check customer authentication, access to staff routes, chat ownership, and frontend request handling.

## Surfaces

| Surface | Role |
|---|---|
| `/` | Customer chat |
| `/api/login`, `/api/logout` | Customer session |
| `/api/chat`, `/api/tickets` | Customer conversation and ticket status |

## See

- [Customer API tests](../../../tests/test_customer_auth.py)
- [Customer agent tests](../../../tests/test_customer_agent.py)
