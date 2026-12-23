# Spec: Tickets, handover and staff desk

- Feature: 09 Tickets and staff desk (Phase 2 Feature 6)
- Status: Done

## 1. Goal
Persist customer tickets and refunds, route issues consistently and give staff terminal tools to resolve handovers safely.

## 2. User stories
- As a customer, I want unresolved issues handed to staff with a ticket number, so that I know what happens next.
- As staff, I want ticket details and controlled status/refund actions, so that issues are resolved without bypassing rules.

## 3. Rules
- T1–T3: Save ticket/refund state in SQLite; retain required ticket fields; persist each refund claim independently; enforce allowed status transitions.
- T4–T7: Create required handovers with priority, triage each ticket, deduplicate open tickets and append a note for repeats.
- T8–T10: Apply customer refund thresholds; show ticket number/status and 24-hour response promise; expose only customer-safe ticket fields.
- T11–T13: Staff terminal lists/opens/replies/updates and approves/rejects individual refund claims with rule recheck; log specified events; customers cannot perform staff actions.

## 4. Acceptance criteria
- T1-a: A new desk/store using the same DB path reads prior tickets/refunds and enforces one refund per line across restart.
- T2/T3-a: Ticket records contain required fields and invalid or closed-state transitions are refused.
- T4/T5-a: Safety, legal and human-request phrases map to the correct reason and baseline priority.
- T6-a: Every new ticket has triage fields, escalation reasons always persist `needs_human=true` through direct and repeated creation, and the record retains the higher of triage and required priority; attaching a refund claim raises an existing ticket to at least high without lowering urgent.
- T7-a: Repeated same-customer/order handover returns the existing open ticket and appends a note.
- T8-a: Eligible refund <= Rs 1,000 is paid; eligible greater amounts create individual claims on one review ticket; ineligible requests pay nothing.
- T9/T10-a: Customer reply/list includes allowed ticket details and never internal notes or other customers.
- T11-a: Staff actions follow ordering, reply/status semantics and recheck refund eligibility before payment.
- T12/T13-a: Required ticket/refund events are logged; customer API cannot change status or approve refunds.

## 5. Edge cases
- DB restart; duplicate concurrent handovers; item becomes ineligible before approval; invalid status transition.

## 6. Not included
- Real payment rails, staff web UI or outbound notifications.

## 7. Questions and client answers
| Question | Client's answer |
|---|---|
| Auto-refund threshold? | Rs 1,000 inclusive. |
| What if a similar open ticket exists? | Reuse it and add a note. |

## 8. Change log
- v1 (2026-12-22): from Phase 2 T1–T13.
