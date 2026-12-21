# Processes context

One job: show verified movements through the running system, from input to
output, without copying implementation into another specification.

## Inputs

- Reference (every run): `../_meta/schema.md`
- Reference (every run): `../objects/CONTEXT.md`
- Reference (every run): `../../TECH-REQUIREMENTS.md`

## Process

1. Read the process matching the user-visible flow.
2. Follow its object links for implementation details.
3. Verify numbered steps against the cited source before editing.

## Check

From the repository root, run
`uv run python -I map/_tools/index.py map/processes` and verify every process
appears in the generated index.
