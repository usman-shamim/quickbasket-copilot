# Plan: Help center knowledge base

- Spec: specs/07-help-center/spec.md

## 1. Approach
Load Markdown pages as Documents, split sections and oversized content, then upsert and search through Pinecone's Documents API. The deployed `qb` schema embeds `chunk_text` with hosted `llama-text-embed-v2` at 1,024 dimensions. Offline tests inject a fake index.

## 2. Files
| File | New or changed | What it does |
|---|---|---|
| copilot/knowledge.py | New | Load, split, index and search help content. |
| copilot/config.py | Changed | Construct Pinecone client/index configuration and model settings. |
| copilot/cli.py | Changed | Add rebuild-index command. |
| tests/test_knowledge.py | New | Test K1–K8 with fake integrations. |
| .gitignore | Changed | Ignore local database/cache artifacts and secrets. |

## 3. Data
Each chunk stores text and metadata: file, title, heading, source. Pinecone index uses configured name and dimension (default 1,024). API keys remain backend-only.

## 4. Functions
| Function | Input | Output | Rules |
|---|---|---|---|
| load_help_pages | folder | list[Document] | K1 |
| split_pages | pages, max_chars | list[Document] | K2 |
| build_index | Pinecone index, namespace, folder | page/chunk counts | K3–K5 |
| HelpSearch.search | query | found/results/error dict | K3, K6–K8 |

## 5. Screens
No screens. CLI prints page and chunk totals after rebuilding.

## 6. Test plan
| Test name | Checks criterion | Test file |
|---|---|---|
| test_K1_only_help_pages_loaded | K1 | tests/test_knowledge.py |
| test_K2_chunks_keep_metadata_and_limit | K2 | tests/test_knowledge.py |
| test_K3_same_embeddings_for_index_and_query | K3 | tests/test_knowledge.py |
| test_K4_pinecone_index_settings | K4 | tests/test_knowledge.py |
| test_K5_rebuild_is_repeatable | K5 | tests/test_knowledge.py |
| test_K6_search_returns_best_three | K6 | tests/test_knowledge.py |
| test_K7_below_cutoff_is_not_found | K7 | tests/test_knowledge.py |
| test_K8_pinecone_error_is_returned | K8 | tests/test_knowledge.py |

## 7. Risks
- Pinecone hosted model access may depend on account plan; validate account eligibility, model name and index dimension before implementation.
- Use the Pinecone Documents API on the `chunk_text` field for both ingestion and search. Use stable IDs and remove stale help IDs after successfully upserting the current corpus. Scope both operations to the help namespace.
