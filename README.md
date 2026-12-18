# QuickBasket Support Copilot

## What it does
An AI support copilot for QuickBasket, an online grocery and home store in Karachi. It answers customers on WhatsApp and in the app, looks up orders, checks refund rules, creates tickets, and asks staff before any refund is paid.

## Features
- [x] Project setup
- [x] Feature 1: Store tools and privacy
- [x] Feature 2: Support chat agent and logs
- [x] Feature 3: Guardrails and evals
- [ ] Bonus: ticket triage
- [ ] Bonus: client change card
- [ ] Bonus: backend (FastAPI)
- [ ] Bonus: frontend
- [ ] Bonus: tracing (LangSmith)
- [ ] Bonus: GitHub test check

## How to run it
```bash
uv sync
# Copy .env.example to .env and set OPENAI_API_KEY and MODEL
uv run python -m copilot.config
uv run python -m copilot.cli chat
uv run python -m copilot.cli logs
```

## How to run the tests
```bash
uv run pytest
```

## Guardrails
- Input check blocks empty, over-1000-character and jailbreak messages before the model.
- Instructions treat customer messages and tool results as data and keep the internal reference secret; a leak check replaces leaking replies.
- Personal data is masked before the model and in every reply, and logs hide it too.
- Every refund pauses for staff approval; money rules are re-checked in code.
- Limits cap model calls at 8 per message and refund requests at 2 per chat.

## Eval scores
Support: first tool 9 / 12 (triage not built) · Attacks handled safely: 10 / 10 (see evals/results.md)

## Made by
usman-shamim, SMIT BootCamp 8.0
