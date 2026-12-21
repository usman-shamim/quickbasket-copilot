# System map entry

This map describes the QuickBasket Support Copilot repository. The repository
source remains authoritative; cards cite source paths and line numbers.

## Route

- Understand a component: start at `objects/CONTEXT.md`, then use the relevant
  cluster `_index.md`.
- Trace a running flow: start at `processes/CONTEXT.md`.
- Plan a code change: start at `effects/CONTEXT.md`, then follow its card links.
- Check card types and status: read `_meta/schema.md`.

## Names

- “Chat” can mean a support-agent turn, the HTTP `POST /chat` route, or the
  terminal chat interface; these are linked but distinct.
- “Ticket” can mean a ticket created by an agent tool or the separate
  `TicketTriage` classification flow.
- “API” means the FastAPI backend unless a card explicitly says frontend API
  client.

## Checks

From the repository root, regenerate indexes with:

```bash
uv run python -I map/_tools/index.py map/objects/runtime map/objects/interfaces map/objects/reference-and-quality map/processes
```

Check map links with:

```bash
uv run python -I map/_tools/links.py map
```

Indexes are generated; do not edit them by hand. Update source citations and
impact links when the code changes.
