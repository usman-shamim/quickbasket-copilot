# Plan: Tickets and staff desk

- Spec: specs/09-tickets-staff-desk/spec.md

## 1. Approach
Keep ticket and refund rules in Python and persist records in SQLite. Reuse Phase 1 refund checks, add triage and deterministic priority escalation, and expose staff-only terminal commands. Customer endpoints return an explicit safe projection of ticket data.

## 2. Files
| File | New or changed | What it does |
|---|---|---|
| copilot/tickets.py | New | SQLite ticket desk and staff refund decisions. |
| copilot/store.py | Changed | Persist refunds and maintain Phase 1 checks. |
| copilot/cli.py | Changed | Add staff ticket commands. |
| copilot/triage.py | Changed | Triage every customer ticket. |
| tests/test_tickets.py | New | Persistence, workflow and refund tests. |

## 3. Data
SQLite tickets have all T2 columns; refund ticket adds SKU and amount. Store keeps refund rows and uniqueness for each order/SKU line.

## 4. Functions
| Function | Input | Output | Rules |
|---|---|---|---|
| TicketDesk.create | customer/reason/summary and optional context | ticket result | T2, T4, T6, T7 |
| TicketDesk.set_status | ticket_id, status | ok/error | T3 |
| TicketDesk.for_customer | customer_id | safe ticket list | T10 |
| approve_refund_ticket | desk, store, ticket_id | payment result | T8, T11 |
| reject_refund_ticket | desk, ticket_id, reason | result | T11 |

## 5. Screens
Terminal commands list open tickets, show details, reply, change status, approve or reject refunds.

## 6. Test plan
| Test name | Checks criterion | Test file |
|---|---|---|
| test_T1_records_survive_restart | T1 | tests/test_tickets.py |
| test_T3_status_moves_enforced | T3 | tests/test_tickets.py |
| test_T7_duplicate_handover_reuses_ticket | T7 | tests/test_tickets.py |
| test_T8_customer_refund_threshold | T8 | tests/test_tickets.py |
| test_T10_customer_projection_hides_internal_note | T10 | tests/test_tickets.py |
| test_T11_approval_rechecks_refund | T11 | tests/test_tickets.py |

## 7. Risks
- SQLite transaction boundaries must protect deduplication and one-refund-per-line constraints.
