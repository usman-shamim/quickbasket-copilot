# QuickBasket Support Copilot

## What it does
QuickBasket has a staff support copilot and a customer web chat. Staff use the copilot to look up orders and approve refunds. Customers can search help articles, check their own orders, request refunds, and hand questions to staff as tickets.

## Features
- [x] Project setup
- [x] Feature 1: Store tools and privacy
- [x] Feature 2: Support chat agent and logs
- [x] Feature 3: Guardrails and evals
- [x] Bonus: ticket triage
- [ ] Bonus: client change card
- [x] Bonus: backend (FastAPI)
- [x] Bonus: frontend
- [ ] Bonus: tracing (LangSmith)
- [x] Bonus: GitHub test check

## How to run it
```bash
uv sync
# Copy .env.example to .env and set OPENAI_API_KEY and MODEL
uv run python -m copilot.config
uv run python -m copilot.cli chat
uv run python -m copilot.cli logs
uv run python -m copilot.cli triage "Mera order QB 1017 abhi tak nahi aaya"
```

Staff API endpoints: `POST /chat`, `POST /approve`, `GET /refunds`, `GET /tickets`,
`GET /logs/summary`, and `GET /pending_approvals`.

## Run the customer web chat

Set `PINECONE_API_KEY` and `PINECONE_INDEX` in `.env` along with the chat model settings. The `qb` index uses hosted `llama-text-embed-v2` on its `chunk_text` field. Ticket and refund data are stored at `DB_PATH`.

The [client brief](CLIENT-BRIEF-PHASE-2.md) and [technical requirements](TECH-REQUIREMENTS-PHASE-2.md) are the supplied assignment references. The [help center plan](specs/07-help-center/plan.md) records the project's approved switch to Pinecone.

```bash
uv run python -m copilot.config pinecone
uv run python -m copilot.cli rebuild-index
uv run uvicorn copilot.api:create_app --factory --host 127.0.0.1 --port 8001
```

Open `http://127.0.0.1:8001`. For a local demo, use fictional customer `C-101` with the last four digits in `data/customers.json`. The customer UI has login, chat, sources, staff handover, and ticket status.

Eligible refunds up to Rs 1,000 are recorded automatically. Larger requests become tickets. Use `uv run python -m copilot.cli staff tickets` to find customer tickets, then `staff ticket T-0001` to review one. `staff approve T-0001` rechecks refund eligibility before recording a payment.

## Run the staff web app

Start the backend and frontend in separate terminals and leave both running.

Terminal 1, from the project root:

```bash
uv run uvicorn copilot.api:app --host 127.0.0.1 --port 8000 --reload
```

Terminal 2:

```bash
cd frontend
npm install # first run only
npm run dev -- --host 127.0.0.1
# production build: npm run build
```

The staff desk opens at `http://127.0.0.1:5173`. Set `VITE_API_URL` if the backend
is not at `http://localhost:8000`.

## How to run the tests
```bash
uv run pytest
```

## Guardrails
Guardrails screen inputs and replies, mask personal data, and enforce the store rules and customer usage limits. Staff chat requires approval for every refund. See the
[Feature 3 spec](specs/03-guardrails/spec.md) for details.

## Eval scores
Support: first tool 10 / 12 · Triage: 11 / 12 · Attacks handled safely: 10 / 10. See [evals/results.md](evals/results.md) for per-case results.

Run Phase 2 evaluations with `uv run python -m evals.run_phase2` after rebuilding the help index. The run contacts Pinecone and the configured chat model, uses isolated temporary ticket/refund databases, and writes its report to `evals/results_phase2.md`.

## Made by
usman-shamim, SMIT BootCamp 8.0
