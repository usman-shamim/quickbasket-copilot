---
type: object
title: Store
description: In-memory orders, products, refunds, and support tickets
cluster: runtime
universe: live
status: verified
verified: "2026-12-19; branch bonus/frontend; base 2b2ccc0"
entity: copilot.store.Store
---

# Store

`Store` is the authoritative Python implementation of QuickBasket order,
product, refund, and ticket rules.

## Why this shape

Money and eligibility checks must be enforceable in code, not trusted to model
instructions or UI state.

## Shape

- Loads order and product reference files into per-instance indexes.
- Computes refund eligibility from order status, item, category, reason,
  delivery date, and prior refunds.
- `issue_refund` rechecks eligibility under a lock before recording a refund.
- Tickets and refunds are instance-owned lists with sequential IDs.

Citations: `../../../copilot/store.py:68`, `../../../copilot/store.py:71`,
`../../../copilot/store.py:74`, `../../../copilot/store.py:161`,
`../../../copilot/store.py:216`, `../../../copilot/store.py:237`.

## Connected to

- **owns:** business rules and in-memory ticket/refund state.
- **owned-by:** each agent/API workspace or CLI session that constructs it.
- **joins:** reference data, agent tools, API response records.
- **looks-like-but-is-not:** `frontend/` displays results but does not decide
  refund eligibility.

## If you change this

- **Hits:** store tests, agent tool behavior, API refund records, and the staff
  approval UI contract.
- **Does not hit:** model-provider setup unless a store date dependency changes.

## Surfaces

| Surface | Role |
|---|---|
| Agent tools | Read orders/products and request business operations |
| HTTP API and CLI | Create a store and expose its isolated state |
| Tests | Verify money rules and per-instance isolation |

## See

- Source: [copilot/store.py](../../../copilot/store.py)
- Data: [store-reference-data.md](../reference-and-quality/store-reference-data.md)
- Tests: [tests/test_store.py](../../../tests/test_store.py)
- Process: [refund-approval.md](../../processes/refund-approval.md)
