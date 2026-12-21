---
type: object
title: Quality checks
description: Fake-backed pytest suite and real-model evaluation runner
cluster: reference-and-quality
universe: live
status: verified
verified: "2026-12-19; branch bonus/frontend; base 2b2ccc0"
entity: tests/ and evals/
---

# Quality checks

The project has deterministic fake-backed tests and a separate evaluation
runner that calls the configured model.

## Why this shape

Unit and API tests must run without secrets or network calls; evals separately
measure real-model tool choice, triage, and attack handling.

## Shape

- `tests/fakes.py` provides a scripted chat model for tests.
- `pytest` discovers tests under `tests/`.
- `evals/run_evals.py` reads cases and attacks, rejects pending refund approvals,
  and writes results plus a separate eval log.

Citations: `../../../tests/fakes.py:14`, `../../../pyproject.toml:25`,
`../../../evals/run_evals.py:22`, `../../../evals/run_evals.py:25`,
`../../../evals/run_evals.py:127`, `../../../evals/run_evals.py:168`,
`../../../evals/run_evals.py:262`.

## Connected to

- **owns:** verification inputs, fake model, and evaluation output.
- **owned-by:** project test/eval commands.
- **joins:** every runtime object and project contracts.
- **looks-like-but-is-not:** eval results are run-specific, not a runtime API
  response or a guarantee about future model behavior.

## If you change this

- **Hits:** `uv run pytest` or the targeted test; real-model changes may require
  `uv run python -m evals.run_evals`.
- **Does not hit:** application behavior when only a test assertion changes.

## Surfaces

| Surface | Role |
|---|---|
| Contributors | Run tests before shipping changes |
| Model provider | Used only by evals and credential-check calls |
| Results/logs | Hold run-specific scores and events |

## See

- Fake model: [tests/fakes.py](../../../tests/fakes.py)
- Tests: [tests/](../../../tests/)
- Runner: [evals/run_evals.py](../../../evals/run_evals.py)
- Eval inputs: [evals/README.md](../../../evals/README.md)
