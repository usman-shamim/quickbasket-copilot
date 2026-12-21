# Runtime objects

One job: route changes in backend behavior to the Python module that owns it.

## Inputs

- Reference (every run): `../../_meta/schema.md`
- Reference (every run): `../../../TECH-REQUIREMENTS.md`

## Objects

- `support-agent.md`: model/tool orchestration and middleware.
- `store.md`: order, product, refund, and ticket rules/state.
- `settings.md`: model/environment configuration.
- `guardrails.md`: privacy, input, leak, approval, and call-limit controls.
- `logs.md`: serialized events and counters.
- `ticket-triage.md`: structured classification and deterministic priority rules.

## Check

Verify source citations, then run
`uv run python -I map/_tools/index.py map/objects/runtime`.
