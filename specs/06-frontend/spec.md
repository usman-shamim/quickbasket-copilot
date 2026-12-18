# Spec: Staff Web Frontend (React + Vite)

- Feature: 06 Frontend (bonus)
- Status: Checked

> A spec says WHAT and WHY. No code or libraries in the rules.

## 1. Goal
QuickBasket staff need a browser workspace to talk to customers through the copilot, approve or reject waiting refunds with a reason, and see what has happened so far: waiting approvals, paid refunds, tickets and the log summary. The web client uses the backend API only; all rules stay in the backend.

## 2. User stories
- As a support agent, I want one screen with the customer chat on the left and the staff desk on the right, so that I can answer and approve without switching pages.
- As a staff member, I want a refund request to stand out with the order, item, reason and amount, and ask me for a reason before I approve or reject it, so that no money moves by accident.
- As a supervisor, I want to see waiting refunds, paid refunds, tickets and log summary counts, so that I can check the desk at a glance.
- As a staff member on a small screen, I want the layout to stack cleanly and controls to stay easy to tap.

## 3. Rules
- **F1:** The frontend is a React app in `frontend/`. From that folder, `npm run dev` starts the local dev app and `npm run build` produces a production build. The API base URL comes from `VITE_API_URL` and defaults to `http://localhost:8000`.
- **F2:** A chat composer sends a customer message with the active thread ID to `POST /chat`. A normal reply appears in the conversation. If the response says a refund needs approval, the app shows the approval request with order ID, SKU, reason and amount in PKR, and the composer is paused until a decision is made or a new chat starts.
- **F3:** The staff desk shows refunds waiting for approval from `GET /pending_approvals`. Each waiting request has a required staff reason field and Approve refund / Reject refund buttons. A decision calls `POST /approve` with the thread ID, decision and reason; the continuation reply appears in the chat when it belongs to the active thread, and the desk refreshes.
- **F4:** The staff desk shows paid refunds from `GET /refunds`, tickets from `GET /tickets`, and the log summary from `GET /logs/summary` in accessible tabs or views. A refresh control reloads all desk data.
- **F5:** Every async action has a visible loading/disabled state and an error state that keeps the user's input and says how to retry. Empty lists teach what belongs there instead of showing nothing.
- **F6:** The interface is keyboard operable, has visible focus, uses real labels and semantic controls, announces new chat messages, keeps touch targets at least 44px, keeps form text at least 16px on small screens, and respects `prefers-reduced-motion`.
- **F7:** The layout is a two-column staff desk on wide screens and a single readable column on narrow screens, with no horizontal overflow at 320px width. The design uses one deliberate palette, type system and spacing scale persisted in the project design system.
- **F8:** A new chat starts a fresh thread ID and clears the local conversation; pending refunds for other threads remain in the desk queue.

## 4. Acceptance criteria
- **F1-a:** From `frontend/`, `npm run build` completes with no errors; `npm run dev` serves the app.
- **F2-a:** Typing a customer message and sending it adds the customer message and the copilot reply to the conversation; the request sends the active thread ID.
- **F2-b:** A response with `needs_approval: true` shows a refund approval slip with order `QB-1001`, SKU `F-102`, reason `damaged` and amount `PKR 520`; the composer is disabled with "Waiting for staff approval" until resolved or a new chat starts.
- **F3-a:** With an empty reason, Approve refund shows a validation error and sends no request. With a reason, approving sends `approve` and the reason, shows the continuation reply, and clears the waiting request.
- **F3-b:** Rejecting with a reason sends `reject` and the reason, pays nothing, and removes the waiting request.
- **F4-a:** The Refunds, Tickets and Log summary views show the API data, loading text while fetching, a teaching empty state when empty, and a retry action when the API is unreachable.
- **F5-a:** If sending or deciding fails, the error appears near the action, the typed message or reason is kept, and the action can be retried.
- **F6-a:** Every control is reachable by Tab, focus is visible, the send composer has a visible label, new replies are announced with a live region, and reduced motion turns off entrance transforms.
- **F7-a:** At 320px and 375px the chat and desk stack without horizontal scrolling; at 1440px they sit side by side with a fixed-width desk column.
- **F8-a:** New chat changes the thread ID, clears the local messages and approval slip, and does not remove other threads' waiting approvals.

## 5. Edge cases
- The API is down on first load: the desk shows an error with a retry action; chat still accepts input and shows a clear send error.
- A waiting refund arrives for a different thread while the desk is open: a manual refresh or a decision refreshes the queue.
- Very long customer messages, long refund reasons and long ticket summaries wrap instead of overflowing.
- Amounts display with thousands separators and `PKR`; counts show zero when the log file does not exist yet.
- Double-clicking Send or a decision does not send twice while the action is loading.
- Switching tabs does not lose the waiting queue or the chat.

## 6. Not included
- Login, roles or authentication.
- Editing or deleting refunds, tickets or logs from the browser.
- Markdown rendering or file uploads in chat.
- Real-time streaming or WebSockets.

## 7. Questions and client answers
| Question | Client's answer |
|---|---|
| Where does the browser get data? | Only from the FastAPI backend endpoints. |
| Is login needed? | No, this bonus is local staff tooling. |
| What should happen after a refund approval? | Show the continuation reply in the chat and refresh the desk lists. |
| Does the browser need to talk to the CLI? | No. |

## 8. Change log
- v1 (2026-12-18): first version, from Bonus 4 in the assignment guide.
