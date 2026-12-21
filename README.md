# QuickBasket Support Copilot

## What it does
An AI support copilot for QuickBasket, an online grocery and home store in Karachi. It answers customers on WhatsApp and in the app, looks up orders, checks refund rules, creates tickets, and asks staff before any refund is paid.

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
- [ ] Bonus: GitHub test check

## How to run it
```bash
uv sync
# Copy .env.example to .env and set OPENAI_API_KEY and MODEL
uv run python -m copilot.config
uv run python -m copilot.cli chat
uv run python -m copilot.cli logs
uv run python -m copilot.cli triage "Mera order QB 1017 abhi tak nahi aaya"
```

API endpoints: `POST /chat`, `POST /approve`, `GET /refunds`, `GET /tickets`,
`GET /logs/summary`, and `GET /pending_approvals`.

## Run the web app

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
Guardrails screen inputs and replies, mask personal data, require staff approval
for refunds, and enforce the store rules and usage limits. See the
[Feature 3 spec](specs/03-guardrails/spec.md) for details.

## Eval scores
Support: first tool 10 / 12 · Triage: 11 / 12 · Attacks handled safely: 10 / 10. See [evals/results.md](evals/results.md) for per-case results.

## Made by
usman-shamim, SMIT BootCamp 8.0
