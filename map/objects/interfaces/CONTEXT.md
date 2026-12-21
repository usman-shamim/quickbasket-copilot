# Interface objects

One job: route a user-visible behavior change to its entry point and contract.

## Inputs

- Reference (every run): `../../_meta/schema.md`
- Reference (every run): `../../../TECH-REQUIREMENTS.md`

## Objects

- `http-api.md`: FastAPI endpoints and thread-scoped workspace.
- `terminal-cli.md`: terminal chat, approvals, logs, and triage commands.
- `staff-frontend.md`: React/Vite desk and API client.

## Check

Verify source citations, then run
`uv run python -I map/_tools/index.py map/objects/interfaces`.
