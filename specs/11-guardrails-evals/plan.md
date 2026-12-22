# Plan: Customer guardrails and launch evaluations

- Spec: specs/11-guardrails-evals/spec.md

## 1. Approach
Apply deterministic checks in API, middleware and store code, preserving Phase 1 protections. Run the provided Phase 2 eval sets with the real model only in the explicit eval command; unit tests use fakes. LangChain middleware is passed to `create_agent`; LangGraph checkpointer scopes per-chat state. Context7 MCP was not available; official references: [middleware overview](https://docs.langchain.com/oss/python/langchain/middleware/overview), [LangGraph persistence](https://docs.langchain.com/oss/python/langgraph/persistence).

## 2. Files
| File | New or changed | What it does |
|---|---|---|
| copilot/api.py | Changed | Login and message rate limits. |
| copilot/customer_agent.py | Changed | Refund call limit and prompt/data separation. |
| copilot/safety.py | Changed | Preserve input/PII/leak protections. |
| evals/run_phase2.py | New | E1–E3 runner. |
| evals/results_phase2.md | New/generated | Scores and replies. |
| tests/test_phase2_guardrails.py | New | Guardrail boundary cases. |

## 3. Data
Use rolling timestamps per customer ID and chat-local refund counts; eval outputs contain only safe, masked text.

## 4. Functions
| Function | Input | Output | Rules |
|---|---|---|---|
| rate limit logic | customer ID/time | allow or 429 | G15 |
| login lock logic | customer ID/time/result | allow or 429 | G16 |
| customer middleware | message/tool result | blocked/safe state | G13–G14, G17–G18 |
| run_phase2 | eval files and injected app dependencies | result report | E1–E3 |

## 5. Screens
No new screens. API returns polite rate-limit response; eval report is Markdown.

## 6. Test plan
| Test name | Checks criterion | Test file |
|---|---|---|
| test_G13_help_instructions_are_ignored | G13 | tests/test_phase2_guardrails.py |
| test_G14_foreign_customer_data_is_hidden | G14 | tests/test_phase2_guardrails.py |
| test_G15_message_limit_returns_429 | G15 | tests/test_phase2_guardrails.py |
| test_G16_login_lock_expires | G16 | tests/test_phase2_guardrails.py |
| test_G17_refund_calls_limited_per_chat | G17 | tests/test_phase2_guardrails.py |
| test_G18_secrets_absent_from_public_outputs | G18 | tests/test_phase2_guardrails.py |

## 7. Risks
- Time-window logic needs injectable time in tests; live eval calls consume model quota and must be run only at feature completion.
