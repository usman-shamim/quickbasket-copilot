---
type: object
title: Project contracts
description: Client, technical, and feature-level requirements
cluster: reference-and-quality
universe: live
status: verified
verified: "2026-12-19; branch bonus/frontend; base 2b2ccc0"
entity: CLIENT-BRIEF.md, TECH-REQUIREMENTS.md, specs/
---

# Project contracts

Project contracts record customer goals, technical invariants, and feature
acceptance criteria that constrain implementation.

## Why this shape

Separating what must be true from code structure makes changes testable and
keeps interface contracts visible to implementers.

## Shape

- `CLIENT-BRIEF.md` defines business goals and product rules.
- `TECH-REQUIREMENTS.md` defines module/API/log/test contracts.
- Each numbered `specs/` feature contains a spec, plan, and tasks; the example
  library is a reference example, not a live application path.

Citations: `../../../CLIENT-BRIEF.md:1`,
`../../../TECH-REQUIREMENTS.md:1`, `../../../TECH-REQUIREMENTS.md:66`,
`../../../specs/README.md:3`.

## Connected to

- **owns:** requirements and acceptance criteria.
- **owned-by:** product/assignment decisions.
- **joins:** implementation modules, tests, and evaluations.
- **looks-like-but-is-not:** `specs/_example-library-loans/` is a ghost example,
  not a QuickBasket feature.

## If you change this

- **Hits:** affected implementation, acceptance tests, plans, and task status.
- **Does not hit:** unrelated feature contracts.

## Surfaces

| Surface | Role |
|---|---|
| Contributors and agents | Read before implementing a feature |
| Tests | Encode selected acceptance criteria |
| Runtime | Not loaded directly except policy data consumed by the agent |

## See

- Business brief: [CLIENT-BRIEF.md](../../../CLIENT-BRIEF.md)
- Technical contract: [TECH-REQUIREMENTS.md](../../../TECH-REQUIREMENTS.md)
- Feature catalog: [specs/README.md](../../../specs/README.md)
