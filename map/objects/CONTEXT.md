# Objects context

One job: route from a project noun to the source file that owns its behavior.

## Inputs

- Reference (every run): `../_meta/schema.md`
- Reference (every run): `../../TECH-REQUIREMENTS.md`
- Reference (every run): `../../CLIENT-BRIEF.md`

## Process

1. Pick a cluster by the editor's question, not by source-folder layout.
2. Read one card and verify its cited source before changing code.
3. Treat the linked source as authoritative; cards are an index, not a second spec.
4. Refresh the cluster index after card edits.

## Clusters

- `runtime/`: agent, store, model configuration, guardrails, logs, and triage.
- `interfaces/`: the HTTP API, terminal CLI, and staff web frontend.
- `reference-and-quality/`: reference data, project contracts, toolchain,
  automated tests, and live-model evaluations.

## Check

From the repository root, run
`uv run python -I map/_tools/index.py map/objects/runtime map/objects/interfaces map/objects/reference-and-quality`.
Each generated cluster index should list its cards.
