# Tasks: Help center knowledge base

- Plan: specs/07-help-center/plan.md

- [x] 1 (K1–K2): Add page loading and heading-aware chunking | Files: copilot/knowledge.py, tests/test_knowledge.py | Done when: tests cover metadata and 800-character limit.
- [x] 2 (K3–K4): Add configured Pinecone index and `llama-text-embed-v2` settings | Files: copilot/config.py, tests/test_knowledge.py | Done when: index name, model and 1,024 default dimension are covered with fakes.
  - [x] K4 connection: Open the configured index and report its stats with `uv run python -m copilot.config pinecone`.
- [x] 3 (K5): Implement repeatable index rebuild and CLI command | Files: copilot/knowledge.py, copilot/cli.py, tests/test_help_search.py | Done when: repeated rebuild reports same totals.
- [x] 4 (K6–K8): Implement top-three thresholded search with error result | Files: copilot/knowledge.py, tests/test_help_search.py | Done when: result ordering, cutoff and failure are covered.
- [x] Last: run `uv run pytest`, set spec status to Done | Done when: all tests are green.
