# Technical requirements, Phase 2: QuickBasket Customer Assistant

`CLIENT-BRIEF-PHASE-2.md` defines what to build. This file defines the executable contracts for setup, settings, APIs, logs, tests, and evaluations. Phase 1 requirements remain unchanged unless this file explicitly extends them. The supplied brief's historical Qdrant/Gemini passages are superseded by the approved Pinecone/Llama decision below; the brief itself remains unchanged.

## 1. Setup

- **P1:** Add `fastapi`, `uvicorn`, `pinecone`, and `httpx` (development/test dependency). Do not add `langchain-community` or a second vector database.
- **P2:** Add the settings in section 3 to `.env.example`.
- **P3:** `copilot/config.py` provides `get_vector_client()` and `get_pinecone_index()`. `python -m copilot.config pinecone` checks the configured index and prints its name, dimension, and vector count.
- **P4:** Help retrieval uses the existing `qb` Pinecone index and Pinecone hosted inference with `llama-text-embed-v2` at 1,024 dimensions. Indexing and querying use the same `chunk_text` field.
- **P5:** `.gitignore` ignores `db/` and runtime logs.
- **P6:** Setup and help-search tests work without network access by injecting fakes.
- **P7:** All Phase 1 tests still pass.

## 2. Folders

```
copilot/
  knowledge.py        Help pages, chunks, Pinecone index, and search
  customer_agent.py   Customers, login, and the customer assistant
  tickets.py          Tickets, handovers, and refund tickets
  api.py              FastAPI backend
web/                  Customer web chat
data/help/            Help pages
data/customers.json   Fictional customers
db/                   SQLite ticket/refund database
```

## 3. Settings and commands

| Setting | Example | Purpose |
|---|---|---|
| `PINECONE_API_KEY` | (your key) | Pinecone authentication; never commit it |
| `PINECONE_INDEX` | `qb` | Existing help index |
| `EMBEDDING_MODEL` | `llama-text-embed-v2` | Hosted Pinecone embedding model |
| `EMBEDDING_DIM` | `1024` | Index dimension |
| `MIN_SCORE` | `0.34` | Help-search cutoff |
| `DB_PATH` | `db/quickbasket.db` | SQLite tickets and refunds |
| `FRONTEND_ORIGIN` | `http://localhost:3000` | Allowed browser origin |
| `MAX_MESSAGES_PER_10_MIN` | `20` | Customer chat rate limit |

Phase 1 settings (`MODEL`, `OPENAI_API_KEY`, `STORE_TODAY`, and `REQUESTS_PER_MINUTE`) remain required where applicable.

| Task | Command |
|---|---|
| Check Pinecone | `uv run python -m copilot.config pinecone` |
| Rebuild the help index | `uv run python -m copilot.cli rebuild-index` |
| Start the customer backend | `uv run uvicorn copilot.api:create_app --factory --reload` |
| Staff ticket commands | `uv run python -m copilot.cli staff tickets` and related `staff ticket/reply/status/approve/reject` commands |
| Phase 2 evals | `uv run python -m evals.run_phase2` |

## 4. Public contracts

### `copilot/config.py`

- `get_vector_client()` returns a Pinecone client configured from `PINECONE_API_KEY`.
- `get_pinecone_index()` returns the configured `PINECONE_INDEX` (default `qb`).
- `embedding_model()` validates `EMBEDDING_MODEL=llama-text-embed-v2`.
- `embedding_dim()` validates `EMBEDDING_DIM=1024`.
- `help_min_score()` returns a value from 0 through 1.

### `copilot/knowledge.py`

- `load_help_pages(folder="data/help")` returns one LangChain `Document` per Markdown file with `file` and `title` metadata.
- `split_pages(pages, max_chars=800)` returns source-labeled chunks with `file`, `title`, `heading`, and `source` metadata.
- `build_index(index, namespace="quickbasket-help", folder="data/help")` upserts every chunk's `chunk_text` and removes stale help records. It returns page and chunk counts.
- `HelpSearch(index, namespace="quickbasket-help", min_score=0.6)` provides `search(query)`.
- `HelpSearch.search(query)` returns `{"found": bool, "results": [{"text", "source", "file", "score"}], "error": str | None}` with at most three best-first results. It returns no results below the cutoff and fails closed when Pinecone is unavailable.

### `copilot/tickets.py`

- `TicketDesk(db_path=":memory:")` stores tickets in SQLite and migrates existing databases safely.
- `desk.create(customer_id, reason, summary, category="other", priority=None, order_id=None, chat_summary="", refund=None, language="english", needs_human=False)` returns the documented ticket result and persists all triage fields.
- `desk.get(ticket_id)` returns every stored ticket field, including `category`, `priority`, `language`, `needs_human`, `order_id`, `summary`, and `refund`.
- `desk.for_customer(customer_id)` returns only the customer-safe projection: `ticket_id`, `status`, `summary`, `order_id`, and `staff_reply`.
- Status transitions, deduplication, staff replies, refund approval, and refund rejection follow the Phase 2 ticket rules. Refund claims are individual durable records; approval/rejection accepts an optional `claim_id`, and approval rechecks store rules in Python.

### `copilot/customer_agent.py`

- `load_customers`, `check_login`, `CustomerContext`, `CUSTOMER_TOOL_NAMES`, `build_customer_agent`, and `chat_once` retain their documented names and signatures.
- The eight customer tools are `search_help`, `get_my_orders`, `get_order`, `find_products`, `check_refund`, `request_refund`, `create_ticket`, and `check_my_tickets`.
- Customer identity comes only from authenticated context. Any likely help/policy turn must be grounded before a reply is returned, including English, Urdu, and Roman Urdu phrasing. Help answers emit only a short masked excerpt from a relevant successful search result with its paired source; missing, empty, irrelevant, or failed search returns the not-found/ticket fallback. A `not_found` ticket is created when the customer explicitly asks for staff/ticket handling.
- Every ticket path runs triage when possible and persists `category`, `priority`, `language`, `order_id`, `summary`, and `needs_human`. Triage failure preserves safe reason defaults.

### `copilot/api.py`

`create_app(model=None, store=None, desk=None, search=None, customers=None, log_path="logs/copilot.jsonl", frontend_origin=None, max_messages=None)` returns the FastAPI customer app with `/api/health`, `/api/login`, `/api/logout`, `/api/chat`, and `/api/tickets`. Start it with `uv run uvicorn copilot.api:create_app --factory --reload`. The module-level `copilot.api:app` remains the Phase 1 staff app. Authentication, ownership, rate limits, CORS, masking, and staff-only refund actions remain enforced.

## 5. Logs and guardrails

Use the Phase 1 JSONL format with customer IDs on customer events. Never log tokens, keys, unmasked personal data, or long message text. Preserve input checks, PII masking, prompt-leak checks, model/tool call limits, ownership checks, refund thresholds, and authenticated session boundaries.

## 6. Tests

Tests never call live Pinecone or a live model. Inject fake search/model services and assert public behavior: provider configuration, help result shape, ticket persistence across restart and migration, triage fields on direct handover and refund tickets, ownership, fallback behavior, authentication, rate limits, and refund safety. Name acceptance tests after their rule IDs.

## 7. Evaluation

`uv run python -m evals.run_phase2` runs help retrieval, handover, and attack cases against the configured Pinecone `qb` index and hosted `llama-text-embed-v2` embeddings. It writes scores and short replies to `evals/results_phase2.md` and logs to `logs/evals_phase2.jsonl`. A live evaluation is considered passed only when that report records the result.
