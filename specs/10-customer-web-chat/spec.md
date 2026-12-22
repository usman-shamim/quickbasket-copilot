# Spec: Customer web chat

- Feature: 10 Customer web chat (Phase 2 Feature 7)
- Status: Checked

## 1. Goal
Customers need a phone-friendly website where they can log in, chat with QuickBasket support, view citations and follow tickets.

## 2. User stories
- As a customer, I want to chat and see cited sources, so that I can resolve common questions.
- As a customer, I want to view tickets or ask for a person, so that I can get human follow-up.

## 3. Rules
- W1: Login asks customer ID and phone last four and explains failure.
- W2: Chat shows messages and disables Send with a typing indicator while waiting.
- W3–W5: Show answer sources, created ticket number/status, and customer's tickets with staff replies.
- W6–W7: Provide Talk to a person, New chat and Log out actions.
- W8: Keep secrets out of browser; call only backend; support phone-sized screens.

## 4. Acceptance criteria
- W1-a: Login form submits ID/last four and displays clear error for failed login.
- W2-a: During an in-flight chat request, Send is disabled and typing indicator is visible.
- W3/W4-a: Returned citations appear under the answer and returned ticket details appear in chat.
- W5-a: My tickets displays status and staff reply from authenticated API.
- W6-a: Talk to a person hands over with reason `asked_for_human`.
- W7-a: New chat clears conversation and uses a new chat ID; logout forgets token.
- W8-a: Built assets contain no credentials, browser requests target backend, and layout works at 320px width.

## 5. Edge cases
- Expired session; backend unavailable; empty ticket list; repeated send click; narrow viewport.

## 6. Not included
- Staff web desk, streaming responses, online deployment.

## 7. Questions and client answers
| Question | Client's answer |
|---|---|
| What should customer view expose? | Own tickets, status and staff reply. |

## 8. Change log
- v1 (2026-12-22): from Phase 2 W1–W8.
