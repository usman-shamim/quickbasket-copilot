---
type: object
title: Store reference data
description: Order/product fixtures and policy text consumed by the backend
cluster: reference-and-quality
universe: live
status: verified
verified: "2026-12-19; branch bonus/frontend; base 2b2ccc0"
entity: data/orders.json, data/products.json, data/policies.md
---

# Store reference data

The data files provide order and product facts and policy text used by the
store and support-agent instructions.

## Why this shape

Keeping facts outside the model prompt lets tools retrieve the current fixture
data and keeps refund enforcement in Python.

## Shape

- `Store` loads `orders.json` and `products.json`.
- The agent reads `policies.md` when building its system instructions.
- The map records file roles only; it does not copy customer/order contents.

Citations: `../../../copilot/store.py:71`, `../../../copilot/store.py:74`,
`../../../copilot/store.py:76`, `../../../copilot/agent.py:111`,
`../../../copilot/agent.py:127`.

## Connected to

- **owns:** order/product fixture facts and policy source text.
- **owned-by:** store loader and agent instruction builder.
- **joins:** Store, support-agent, guardrails.
- **looks-like-but-is-not:** feature specs describe acceptance rules; data files
  provide runtime examples.

## If you change this

- **Hits:** store lookup/refund tests, policy-grounded agent behavior, and
  evaluations.
- **Does not hit:** frontend styling or API route definitions.

## Surfaces

| Surface | Role |
|---|---|
| Store | Loads orders and products |
| Agent | Loads store policy text into instructions |
| Tests/evals | Use fixtures as behavior inputs |

## See

- Orders: [data/orders.json](../../../data/orders.json)
- Products: [data/products.json](../../../data/products.json)
- Policies: [data/policies.md](../../../data/policies.md)
- Loader: [copilot/store.py](../../../copilot/store.py)
