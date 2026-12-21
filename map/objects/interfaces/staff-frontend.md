---
type: object
title: Staff frontend
description: React staff desk for customer chat and refund decisions
cluster: interfaces
universe: live
status: verified
verified: "2026-12-19; branch bonus/frontend; base 2b2ccc0"
entity: frontend/src/App.jsx
---

# Staff frontend

The React/Vite staff desk presents a customer conversation and staff approval
queue while sending all business requests to the FastAPI backend.

## Why this shape

The browser stores presentation state only; refund rules and durable
application behavior remain in the backend.

## Shape

- `App.jsx` owns thread, message, approval, and desk-fetch state.
- `api.js` wraps `/chat`, `/approve`, and desk reads.
- Chat, approval, staff desk, and records tabs are separate components.
- `styles.css` and `design-tokens.css` define the current visual system.

Citations: `../../../frontend/src/App.jsx:80`,
`../../../frontend/src/App.jsx:127`, `../../../frontend/src/App.jsx:190`,
`../../../frontend/src/api.js:47`, `../../../frontend/src/api.js:54`,
`../../../frontend/src/api.js:61`, `../../../frontend/src/components/ApprovalSlip.jsx:3`.

## Connected to

- **owns:** browser interaction state and presentation.
- **owned-by:** Vite build/dev server and browser.
- **joins:** HTTP API and frontend feature contract.
- **looks-like-but-is-not:** it does not own model prompts, PII policy, or refund math.

## If you change this

- **Hits:** Vite build, responsive/accessibility behavior, API contract use, and
  `specs/06-frontend/`.
- **Does not hit:** backend rules if the request/response contract and controls
  are unchanged.

## Surfaces

| Surface | Role |
|---|---|
| Browser staff user | Chat, approve/reject, inspect records |
| FastAPI | Receives chat and decision calls; returns desk data |
| Vite | Bundles frontend assets and serves local development UI |

## See

- Source: [frontend/src/App.jsx](../../../frontend/src/App.jsx)
- API client: [frontend/src/api.js](../../../frontend/src/api.js)
- Components: [frontend/src/components/](../../../frontend/src/components/)
- Spec: [specs/06-frontend/spec.md](../../../specs/06-frontend/spec.md)
- Process: [chat-turn.md](../../processes/chat-turn.md)
