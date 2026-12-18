# Spec: Backend API (FastAPI)

- Feature: 05 Backend API (bonus)
- Status: Checked

> A spec says WHAT and WHY. No code, file names or libraries.

## 1. Goal
QuickBasket staff and a future web UI need the support copilot over HTTP instead of only in the terminal. The backend exposes the same chat, refund approval, guardrails and logs through a small JSON API.

## 2. User stories
- As a staff member using a browser, I want to send a customer message on a chat thread and get the copilot's reply, so that I can help customers.
- As a staff member, I want to see when a refund is waiting for approval, then approve or reject it with a reason, so that no money moves without me.
- As a supervisor, I want to list refunds, tickets and the log summary, so that I can check what has happened so far.
- As a developer, I want tests that use the FastAPI test client and the fake model, so that the API is tested without a real key.

## 3. Rules
- **B1:** A chat endpoint accepts a chat thread ID and a customer message. It returns the copilot's reply, or it returns the refund that is waiting for staff approval.
- **B2:** An approve endpoint accepts a thread ID, a decision (approve or reject) and a reason. Approving pays the refund and continues the chat; rejecting pays nothing and continues with a polite reply with the reason.
- **B3:** A refunds endpoint lists refunds that have been paid. A tickets endpoint lists tickets that have been created. A log summary endpoint returns the counts from the log summary.
- **B4:** All guardrails, PII masking, call limits, logging and the plain-Python refund rules work through the API exactly as in the terminal chat.
- **B5:** Each chat thread keeps its own memory; different thread IDs do not share messages, refunds, tickets or pending approvals.
- **B6:** The API is served from one application object; tests can build an application with the fake model and a fresh store and log file, without a real API key.
- **B7:** A staff panel can list refunds that are waiting for approval, including their thread ID, refund details and amount.

## 4. Acceptance criteria
- **B1-a:** Given thread ID `t1` and message "Where is my order QB-1005?" with a scripted reply, when sent to the chat endpoint, then the response is 200, `needs_approval` is false, `reply` equals the scripted reply, and the log has `message_in` and `message_out` for `t1`.
- **B1-b:** Given a message that asks for an eligible refund, when sent to the chat endpoint, then the response is 200, `needs_approval` is true, `reply` is null, and the approval details show tool `issue_refund`, order `QB-1001`, SKU `F-102`, reason `damaged` and amount 520; no refund is paid yet.
- **B1-c:** Given a jailbreak message, when sent to the chat endpoint, then the response is 200 with the exact blocked reply, the fake model received 0 calls, and the log has `guardrail_blocked`.
- **B2-a:** Given a waiting refund, when staff approve with reason "Customer sent a photo", then the response has the continuation reply, the refund is in the refunds list (`RF-0001`, amount 520), and the log has an `approval` with decision `approve` and that reason.
- **B2-b:** Given a waiting refund, when staff reject with reason "Item not eligible", then the response has the continuation reply, no refund is paid, the pending approval is gone, and the log has an `approval` with decision `reject` and that reason.
- **B3-a:** Given a refund and a ticket have happened, when staff request refunds, tickets and log summary, then each response is 200 and matches the store/refund, store/ticket and log summary data.
- **B3-b:** Given no log file yet, when staff request the log summary, then all summary counts are zero.
- **B4-a:** Given a message containing a phone number, when sent to the chat endpoint, then the fake model sees `[PHONE]` and not the raw number.
- **B5-a:** Given the same thread ID used twice, then the second model call sees the first message; a different thread ID sees a fresh chat.
- **B6-a:** Given an application built with the fake model, a fresh store and a temp log path, all API tests run without `.env` or a real API key.
- **B7-a:** Given a waiting refund on a thread, when staff request pending approvals, then the response includes that thread's refund details; after approve or reject it is no longer pending.

## 5. Edge cases
- A message blocked by the input guardrail returns the blocked reply and never calls the model.
- Personal data in the customer message is masked before the model and in the reply; logs hide it too.
- A second refund request after staff approval pauses again for approval; the model call limit resets after each staff decision.
- Calling approve on a thread with no waiting refund returns a 4xx error, not a crash.
- Two application instances created in tests never share stores, tickets, refunds, chats or pending approvals.
- Refund rules are enforced again by the store even after approval (for example a late order is refused).

## 6. Not included
- User accounts, login or authentication tokens.
- A database; data lives in the store for the running server and tests.
- WebSocket or streaming responses.
- The browser UI itself (Bonus 4 uses this API).

## 7. Questions and client answers
| Question | Client's answer |
|---|---|
| What is the request shape for chat? | JSON with `thread_id` and `message`. |
| What is the request shape for approve? | JSON with `thread_id`, `decision` (`approve` or `reject`) and `reason`. |
| What should chat return while waiting for approval? | `reply` null and `needs_approval` true with the refund details. |
| What should the refunds/tickets endpoints return? | Lists of what has happened so far. |
| Does the API need authentication? | Not for this bonus. |

## 8. Change log
- v1 (2026-12-18): first version, from Bonus 3 in the assignment guide.
