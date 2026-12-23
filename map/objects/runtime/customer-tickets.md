---
type: object
title: Customer tickets
description: Store customer handovers and track refund decisions in SQLite
cluster: runtime
universe: live
status: verified
verified: "2026-12-22, phase2/customer-assistant worktree"
entity: copilot.tickets.TicketDesk
---

# Customer tickets

The ticket desk owns customer handovers, notes, replies, and status transitions.

## Why this shape

The browser receives a customer-specific projection while staff use the CLI to read and update the complete record. Refund eligibility is checked in the store at payment time.

## Shape

- `TicketDesk.create` deduplicates active tickets, enforces human review for escalation reasons, retains the higher priority, and persists triage language and human-review state for repeated handovers.
- Refund claims are individual SQLite records under one customer/order ticket, so each SKU remains actionable, raises an existing ticket to at least high priority, and is paid at most once.
- Existing SQLite ticket databases migrate missing triage and refund-claim fields with safe defaults; transactions protect updates and the store prevents paying an order item twice.
- Staff approve or reject claims through the CLI. Approving a claim calls the store's refund checks again.

Citations: `../../../copilot/tickets.py:54`, `../../../copilot/tickets.py:72`, `../../../copilot/tickets.py:199`, `../../../copilot/store.py:71`, `../../../copilot/cli.py:250`.

## Connected to

- **Joins:** [Store](store.md), [Ticket triage](ticket-triage.md), and [Customer API](../interfaces/customer-web.md).

## If you change this

- Check ticket visibility, repeat handovers, refund approval, and tickets across database restarts.

## Surfaces

| Surface | Role |
|---|---|
| `copilot.cli staff` | Staff reads and decisions |
| `/api/tickets` | Customer reads |
| `DB_PATH` | Persistent SQLite database |

## See

- [Ticket desk tests](../../../tests/test_tickets.py)
