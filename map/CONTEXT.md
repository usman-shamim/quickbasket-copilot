# System map context

One job: route an editor from a code change to the live objects and processes
that may be affected. This map never replaces application code, feature specs,
or technical requirements.

## Inputs

- Reference (every run): `../AGENTS.md`
- Reference (every run): `../TECH-REQUIREMENTS.md`
- Reference (every run): `../CLIENT-BRIEF.md`
- Reference (every run): `objects/CONTEXT.md`

Do NOT load the entire map when a cluster index or one card answers the task.
Do NOT read `.env` or runtime log contents to map the code.

## Process

1. Route through `AGENTS.md`, the object or process index, and the change-impact index.
2. Verify each load-bearing claim against its linked source; source code wins over stale documentation.
3. Keep `live`, `leftover`, and `ghost` distinctions explicit. See `_meta/schema.md`.
4. If a change crosses a card's listed boundary, update the affected cards and regenerate indexes.

## Outputs

- Source-cited object and process cards under `objects/` and `processes/`.
- The change routing catalog in `effects/CONTEXT.md`.

## Check

Run `uv run python -I map/_tools/links.py map` from the repository root. Every
map link must resolve; unconfirmed external consumers must remain labeled as
unknown rather than being recorded as absent.
