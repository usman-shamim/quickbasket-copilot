# Spec: Help center knowledge base

- Feature: 07 Help center knowledge base (Phase 2 Feature 4)
- Status: Checked

## 1. Goal
Customers need accurate answers from QuickBasket's help center. Search should retrieve relevant guidance and identify its source, or clearly report that it cannot answer.

## 2. User stories
- As a customer, I want help answers grounded in QuickBasket help pages, so that I receive reliable information.
- As support staff, I want to rebuild and inspect the searchable index, so that updated help pages can be used consistently.

## 3. Rules
- K1: Help pages are Markdown and are the sole source for customer help answers.
- K2: Split pages by headings and long sections into overlapping chunks of at most 800 characters; retain file, title and heading metadata.
- K3: Embed chunks and queries with the configured `llama-text-embed-v2` model.
- K4: Store vectors in the configured Pinecone index using its dense embedding configuration.
- K5: Rebuild refreshes the help documents in their dedicated namespace and reports page and chunk totals without duplicates.
- K6: Search returns at most three best-first chunks with text, source and score.
- K7: Below-cutoff results are reported as not found.
- K8: Search failures return a clear error and do not crash the app.

## 4. Acceptance criteria
- K1-a: Given help Markdown pages, when loaded, then each page is represented and no other policy source is indexed.
- K2-a: Given a long section, when split, then every chunk is at most 800 characters and records file, title, heading and source.
- K3-a: Given indexing and query text, when embedded, then both use the configured `llama-text-embed-v2` model.
- K4-a: Given Pinecone settings, then the configured index and hosted dense embedding model are used; vectors use the configured dimension (1,024 by default).
- K5-a: Given the same pages, when rebuild runs twice, then both runs report identical page and chunk counts.
- K6-a: Given a relevant query, then up to three results are ordered by descending score and include text, source and score.
- K7-a: Given a best score below MIN_SCORE, then found is false and results are empty.
- K8-a: Given an unavailable Pinecone service, then search returns found false and a clear error without raising to the caller.

## 5. Edge cases
- Missing/empty help folder; page with no section heading; Unicode and Urdu text; Pinecone index unavailable or dimension mismatch.

## 6. Not included
- Browser uploads of help pages; hybrid keyword search.

## 7. Questions and client answers
| Question | Client's answer |
|---|---|
| What is the chunk limit? | 800 characters with a small overlap. |
| What sources are allowed? | `data/help/` only for customer help answers. |

## 8. Change log
- v1 (2026-12-22): from Phase 2 K1–K8.
