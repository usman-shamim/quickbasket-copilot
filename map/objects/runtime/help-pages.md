---
type: object
title: Help pages
description: Load, index, and search source-labeled help sections
cluster: runtime
universe: live
status: verified
verified: "2026-12-22, feature/help-center worktree"
entity: copilot/knowledge.py
---

# Help pages

`copilot.knowledge` prepares QuickBasket help content for retrieval.

## Why this shape

Section boundaries keep policy topics together. Each chunk carries the source label needed for customer citations.

## Shape

- `load_help_pages` reads Markdown from `data/help/` in filename order and records the filename and page title.
- `split_pages` uses second-level headings and limits chunks to 800 characters by default, with overlap for long sections.
- `build_index` uses stable IDs in the `quickbasket-help` namespace. It upserts current chunks before deleting stale help IDs.
- `HelpSearch.search` queries the same embedded field and returns up to three ranked chunks with citations when the best score meets the configured cutoff.

Citations: `../../../copilot/knowledge.py:40`, `../../../copilot/knowledge.py:77`, `../../../copilot/knowledge.py:94`, `../../../copilot/knowledge.py:135`.

## Connected to

- **Owns:** Page loading, section boundaries, and chunk metadata.
- **Joins:** Help center requirements and the configured Pinecone Documents API.

## If you change this

- Check the help chunk tests and any consumers of the `file`, `title`, `heading`, and `source` fields.

## Surfaces

| Surface | Role |
|---|---|
| `data/help/` | Supplied Markdown pages |
| `copilot/knowledge.py` | Page and chunk functions |
| `uv run python -m copilot.cli rebuild-index` | Refresh the help namespace |

## See

- [Help center spec](../../../specs/07-help-center/spec.md)
- [Chunking tests](../../../tests/test_knowledge.py)
