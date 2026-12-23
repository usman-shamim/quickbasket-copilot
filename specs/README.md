# specs folder

Each feature gets its own folder with 3 files:

```
specs/
  01-store-tools/
    spec.md    WHAT we build and WHY (rules, acceptance criteria)
    plan.md    HOW we build it (files, functions, LangChain parts, tests)
    tasks.md   Small steps in order, each with a check
  02-agent-logs/
  03-guardrails/
```

- `_templates/` has empty files to copy.
- `_example-library-loans/` shows filled files for a different app. Use it to see the level of detail. Do not copy it.

Phase 2 feature specs are in `07-help-center/` through `11-guardrails-evals/`, matching required build order (help search, customer backend, tickets, customer web chat, guardrails/evals). The current help-search plan targets Pinecone with `llama-text-embed-v2` (1,024 dimensions by default).
