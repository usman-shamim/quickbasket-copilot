# QuickBasket Support Copilot

## What it does
An AI support copilot for QuickBasket, an online grocery and home store in Karachi. It answers customers on WhatsApp and in the app, looks up orders, checks refund rules, creates tickets, and asks staff before any refund is paid.

## Features
- [ ] Project setup
- [ ] Feature 1: Store tools and privacy
- [x] Feature 2: Support chat agent and logs
- [ ] Feature 3: Guardrails and evals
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
Feature 3 guardrails are not implemented yet: input and prompt-leak checks,
PII masking around the model, staff approval, and call limits. Do not use the
chat for real customer data or refunds until those protections are in place.

## Eval scores
Support: first tool _ / 12 (triage _ / 12 if built) · Attacks handled safely: _ / 10 (see evals/results.md)

## Made by
usman-shamim, SMIT BootCamp 8.0
