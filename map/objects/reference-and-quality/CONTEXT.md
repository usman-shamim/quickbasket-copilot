# Reference and quality objects

One job: route edits to source data, requirements, build setup, and verification.

## Inputs

- Reference (every run): `../../_meta/schema.md`
- Reference (every run): `../../../TECH-REQUIREMENTS.md`

## Objects

- `store-reference-data.md`: order/product fixtures and policy text.
- `project-contracts.md`: business, technical, and feature acceptance rules.
- `project-toolchain.md`: Python/uv and Node/npm/Vite setup.
- `quality-checks.md`: fake-backed tests and live-model evaluations.

Never copy secret or customer data into this map.

## Check

Verify source citations, then run
`uv run python -I map/_tools/index.py map/objects/reference-and-quality`.
