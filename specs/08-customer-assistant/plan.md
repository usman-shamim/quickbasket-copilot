# Plan: Customer assistant and backend

- Spec: specs/08-customer-assistant/spec.md

## 1. Approach
Build the customer agent with `create_agent`, context-bound identity and exactly eight tools. FastAPI owns login tokens, authentication, rate limits and response shaping. LangChain documents `create_agent` as the current agent API; LangGraph checkpointers scope short-term memory to a thread. Use customer-qualified thread IDs. Official docs: [agent overview](https://docs.langchain.com/oss/python/langchain/overview), [short-term memory](https://docs.langchain.com/oss/python/langchain/short-term-memory).

## 2. Files
| File | New or changed | What it does |
|---|---|---|
| copilot/customer_agent.py | New | Customer context, tools and agent. |
| copilot/api.py | New/changed | Authenticated FastAPI endpoints. |
| copilot/config.py | Changed | Phase 2 settings. |
| tests/test_customer_agent.py | New | Ownership, tool and memory rules. |
| tests/test_api.py | New | Endpoint, auth and CORS behavior. |

## 3. Data
Session maps opaque token to customer ID; token never enters logs. Agent context carries customer ID. Chat thread ID combines customer ID and chat ID.

Middleware order: customer input guard and audit hooks, model call limit, refund tool call limit, then PII masking. The customer guard checks for disclosure before tools execute. The turn response uses only sources and ticket results from that turn.

## 4. Functions
| Function | Input | Output | Rules |
|---|---|---|---|
| load_customers | path | customer mapping | A1 |
| check_login | customers, customer_id, last4 | bool | A1 |
| build_customer_agent | model, store, desk, search, customers, checkpointer, log_path | agent | A3–A7 |
| chat_once | agent, customer_id, chat_id, message | reply/sources/ticket | A5–A9 |
| create_app | optional dependencies/settings | FastAPI app | A8–A12 |

## 5. Screens
Backend only; browser screens are specified in Feature 10.

## 6. Test plan
| Test name | Checks criterion | Test file |
|---|---|---|
| test_A1_login_failures_are_indistinguishable | A1 | tests/test_api.py |
| test_A2_token_required_and_revoked | A2 | tests/test_api.py |
| test_A3_customer_id_from_session_context | A3 | tests/test_customer_agent.py |
| test_A4_exact_customer_tools | A4 | tests/test_customer_agent.py |
| test_A5_help_sources_and_no_guessing | A5 | tests/test_customer_agent.py |
| test_A6_chat_memory_is_customer_scoped | A6 | tests/test_customer_agent.py |
| test_A7_foreign_order_matches_missing | A7 | tests/test_customer_agent.py |
| test_A10_auth_and_cors | A10 | tests/test_api.py |

## 7. Risks
- Session and in-memory limiter state reset at restart per technical brief; persistent ticket/refund records do not.
