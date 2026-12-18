# Plan: Frontend (React + Vite)

- Spec: specs/06-frontend/spec.md

> A plan says HOW. Do not add new rules here. If a rule is missing, add it to the spec first.

## 1. Approach
Build a single-page staff desk in `frontend/` with React and Vite. No router: one workspace with two regions, a chat console and a staff desk. The browser holds only UI state (active thread, local messages, pending slip, form inputs, fetch states); every business rule and guardrail stays in the FastAPI backend. A small `api.js` module wraps `fetch` with the API base URL, timeout/error normalization and the endpoint functions.

Visual direction (from /design product + create): a QuickBasket support desk, not a generic SaaS dashboard. Warm wheat-paper canvas, pine ink, deep leaf primary and amber attention color; a printed grocery-ledger feel using a serif display face for the wordmark/section titles, IBM Plex Sans for controls and IBM Plex Mono for order IDs, amounts and counts. Composition is an operations split desk: chat working field on the left, a ruled staff desk on the right with waiting approvals first (attention), then tabbed refunds / tickets / log summary. Panels are divided by 1px rules, not nested cards; the approval slip is a receipt-like block with dashed rules and no shadow.

## 2. Files
| File | New or changed | What it does |
|---|---|---|
| frontend/package.json | new | React, Vite, plugin, fontsource; scripts `dev`, `build`, `preview` |
| frontend/vite.config.js | new | React plugin, dev port 5173 strict, proxy/alias none needed |
| frontend/index.html | new | document shell, title, font preload not needed |
| frontend/src/main.jsx | new | React root |
| frontend/src/App.jsx | new | workspace state, chat, desk, approval flows, tabs |
| frontend/src/api.js | new | API base URL and endpoint helpers |
| frontend/src/styles.css | new | design tokens, layout, states, transitions, responsive rules |
| frontend/src/components/*.jsx | new | ChatConsole, ApprovalSlip, StaffDesk, RefundQueue, RecordsTabs, StatusNotice as needed |
| frontend/README.md | new | run/build/API base notes |
| .gitignore | changed | ignore frontend/node_modules and frontend/dist |
| README.md | changed | tick frontend bonus and add run commands |
| specs/06-frontend/* | new | spec, plan, tasks |
| .commandcode/design/design-system.md, design-system.html | new | design system tokens and visual specimen (local, gitignored) |

## 3. Data
API requests:
```json
POST /chat    {"thread_id": "web-...", "message": "..."}
POST /approve {"thread_id": "web-...", "decision": "approve", "reason": "..."}
```
API reads:
`GET /pending_approvals`, `GET /refunds`, `GET /tickets`, `GET /logs/summary`.
UI state shape:
```js
threadId: "web-" + random id
messages: [{id, role: "customer" | "copilot", text, pending?}]
approval: null | {thread_id?, tool, order_id, sku, reason, amount, args}
chatStatus: "idle" | "sending" | "error"
desk: {
  approvals: {status: "loading"|"ok"|"error", items: [], error},
  refunds: {status, items, error},
  tickets: {status, items, error},
  summary: {status, data, error}
}
reasonDrafts: {[thread_id]: string}
decisionState: {[thread_id]: "idle"|"busy"|"error", error?}
```
Log summary keys from backend: `messages_in`, `messages_out`, `tool_calls`, `guardrail_blocks`, `input_blocks`, `output_blocks`, `refunds_approved`, `errors`.

## 4. Functions / modules
| Module | Responsibility | Rules |
|---|---|---|
| `api.js` | `apiBase()` from `VITE_API_URL` default `http://localhost:8000`; `sendChat(threadId, message)`, `sendDecision(threadId, decision, reason)`, `fetchPendingApprovals()`, `fetchRefunds()`, `fetchTickets()`, `fetchLogSummary()`; normalize non-2xx and network failures to readable Error messages | F1, F2, F3, F4, F5 |
| `App.jsx` | create thread ID with `crypto.randomUUID`; manage messages, approval slip, composer value, desk refresh; append continuation reply to active chat; show errors; new chat reset | F2, F3, F5, F8 |
| `ChatConsole.jsx` | conversation transcript with `role="log"`/`aria-live="polite"`, message rows, approval slip, composer form with visible label, Enter-to-send and Shift+Enter newline, disabled/loading states, error retry | F2, F5, F6 |
| `ApprovalSlip.jsx` | receipt-like approval block showing order, item, reason, amount `PKR` via `Intl.NumberFormat("en-PK")`; reason input (required), Approve refund and Reject refund; busy/error states | F2, F3, F5 |
| `StaffDesk.jsx` | desk header with refresh; waiting approvals queue; tabs Refunds / Tickets / Log summary; loading/empty/error states; requires reason per waiting refund; remove/refresh after decision | F3, F4, F5, F6 |
| `RecordsTabs.jsx` | accessible tablist/tab/tabpanel with arrow/Home/End keyboard navigation; tables for refunds/tickets with tabular numbers; summary definition list; empty states | F4, F6 |
| `styles.css` | CSS custom property tokens for color/type/space/radius; 1px rules layout; responsive grid; focus-visible; reduced-motion; 16px form text under 640px | F6, F7 |

## 5. Screens
Single workspace `/`:
- **Top rail:** QuickBasket wordmark + "Support desk" label; active thread short ID; link-like text anchor for "Chat" and "Staff desk" on narrow screens or just clear labels; store note "Karachi · orders for 21 Dec 2026"? Use generic "Karachi support" no fake data.
- **Chat console (left):** session strip (thread ID, New chat button); transcript; empty state ("Start with what the customer said. Order IDs, refund checks and tickets use live store data."); approval slip; composer + guardrail note. Focus stays visible; sending disables.
- **Staff desk (right):** heading "Desk" + Refresh; "Waiting for approval" queue first; then tabs Refunds / Tickets / Log summary. Each view has its own loading/empty/error.
- **States:** initial desk loading; API offline error with retry; chat send error with retry (keeps input); approval reason error; decision busy; empty queue/refunds/tickets; zero summary; overflow wrap; narrow stacked composition.

## 6. Test plan
| Check | Covers | How |
|---|---|---|
| npm run build | F1-a | run in frontend/ |
| manual dev + browser check | F1, F2, F3, F4, F5, F6, F7, F8 | run uvicorn + vite, exercise chat, approval slip, approve/reject, tabs, error/empty states, keyboard, 320/375/768/1440 viewports |
| design check script | F7 | run design skill `scripts/check.mjs` on frontend and design-system.html; fix FAILs |
| API integration smoke | F2, F3, F4 | browser tests against live backend (or mocked example if no key; backend fake tests already cover logic) |

## 7. Risks
- The live backend needs OPENAI_API_KEY for real chat; for browser verification we can use a local fake-model server if the real key is unavailable, and the app still talks to the real API contract.
- Fontsource packages add build size; Vite bundles only used woff2 files.
- Table views must scroll or restructure at 320px without breaking page width.
- Design-system files live under `.commandcode/design/` which is gitignored; the real tokens still live in `frontend/src/styles.css` and are committed.
