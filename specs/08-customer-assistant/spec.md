# Spec: Customer assistant and backend

- Feature: 08 Customer assistant and backend (Phase 2 Feature 5)
- Status: Done

## 1. Goal
Let customers safely ask about help topics, their own orders, products, refunds and tickets through an authenticated website backend.

## 2. User stories
- As a customer, I want a private chat tied to my account, so that I can get help about my own purchases.
- As a customer, I want replies in my language with cited help sources, so that I can trust the answer.

## 3. Rules
- A1–A3: Login uses customer ID and phone last four; failures are indistinguishable; session token is unguessable; identity comes only from session.
- A4–A7: Exactly eight tools; every likely help turn is searched by the application from the original message and every answer is grounded in a relevant search excerpt with its matching source; order facts come from tools; chat memory is isolated by customer and chat; foreign/missing orders have identical responses.
- A8–A12: Provide health/login/logout/chat/ticket endpoints; return reply, sources and ticket; require auth and configured CORS; recover from tool failures; logs include customer ID but never tokens.

## 4. Acceptance criteria
- A1-a: Unknown ID and wrong digits return the same 401 detail.
- A2-a: Successful login returns a high-entropy token and protected endpoints reject missing/invalid tokens.
- A3-a: Customer ID in all data access is taken from authenticated session context.
- A4-a: Agent exposes exactly the named eight customer tools.
- A5-a: Policy turns query help once and emit only a relevant excerpt with its matching source. They complete before the model can call order or refund tools. Search supports English, Urdu and Roman Urdu evidence. Unsupported results offer a ticket. An explicit ticket request or acceptance in the same chat creates a `not_found` ticket. Order details are tool sourced.
- A6-a: Same customer/chat retains history; another chat or customer sees none of it.
- A7-a: Foreign and nonexistent order lookups return identical customer-visible text.
- A8/A9-a: Health and authenticated API endpoints return the documented response shapes, including sources and optional ticket.
- A10-a: Unauthorized calls return 401 and browser CORS allows only configured origin.
- A11/A12-a: Simulated tool failure produces apology/ticket offer; logs include customer_id and omit session token.

## 5. Edge cases
- Expired/logged-out token; same chat ID across customers; unavailable help search; malformed order identifier.

## 6. Not included
- Real account registration, password reset or payment processing.

## 7. Questions and client answers
| Question | Client's answer |
|---|---|
| Login method? | Customer ID plus phone last four. |
| Can customer ID come from a prompt? | No, session only. |

## 8. Change log
- v1 (2026-12-22): from Phase 2 A1–A12.
