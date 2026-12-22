---
type: object
title: Help pages
description: Load Markdown help pages and split them into source-labeled chunks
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

Citations: `../../../copilot/knowledge.py:35`, `../../../copilot/knowledge.py:50`, `../../../copilot/knowledge.py:72`.

## Connected to

- **Owns:** Page loading, section boundaries, and chunk metadata.
- **Joins:** Help center requirements and the planned Pinecone index rebuild.

## If you change this

- Check the help chunk tests and any consumers of the `file`, `title`, `heading`, and `source` fields.

## Surfaces

| Surface | Role |
|---|---|
| `data/help/` | Supplied Markdown pages |
| `copilot/knowledge.py` | Page and chunk functions |

## See

- [Help center spec](../../../specs/07-help-center/spec.md)
- [Chunking tests](../../../tests/test_knowledge.py)
