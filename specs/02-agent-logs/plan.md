# Plan: Support chat agent and logs

- Spec: specs/02-agent-logs/spec.md

> A plan says HOW. Do not add new rules here. If a rule is missing, add it to the spec first.

## 1. Approach
Use LangChain 1.x `create_agent` with five small tools that call the store and return text. Hold chat memory in LangGraph's in-memory checkpointer keyed by a chat ID. Put the policy text and behaviour rules in the system instructions. Add a small logging module that masks personal data, truncates text and writes JSON Lines. Build a terminal chat command that shows tool steps, prints the reply once at the end, and supports `new` and `exit`. Guardrails, approval and limits are added in Feature 3.

## 2. Files
| File | New or changed | What it does |
|---|---|---|
| copilot/logs.py | new | `log_event` and `summarize_logs`; masks PII in every value, truncates text, writes JSON Lines |
| copilot/agent.py | new | `TOOL_NAMES`, `build_agent`; five tools, instructions, memory, logging wrappers |
| copilot/cli.py | new | `chat` and `logs` (with `--last N`) commands |
| tests/test_logs.py | new | L1 to L8 tests |
| tests/test_agent.py | new | R24 to R29 tests with the fake model |
| README.md | changed | tick implemented features and add run commands |

## 3. Data
Log lines (one JSON object per line in `logs/copilot.jsonl`):
```json
{"time": "2026-12-21T14:05:09", "level": "INFO", "event": "message_in", "thread_id": "3f2a", "text": "Where is QB-1001?", "chars": 17}
{"time": "2026-12-21T14:05:10", "level": "INFO", "event": "tool_call", "thread_id": "3f2a", "tool": "get_order", "args": {"order_id": "QB-1001"}, "ok": true, "ms": 3}
{"time": "2026-12-21T14:05:11", "level": "INFO", "event": "message_out", "thread_id": "3f2a", "text": "Your order is delivered."}
```
`tool_call.args` is a dict; values inside it are masked before writing. `guardrail_blocked.text` is capped at 200 characters (Feature 3); message text is capped at 500.

## 4. Functions
| Function | Input | Output | Rules |
|---|---|---|---|
| `log_event(path, event, level="INFO", **fields)` | file path, event, level, details | writes one JSON line and returns it as a dict; makes the folder if needed; masks PII in every text, dict and list | L1, L2, L4 |
| `summarize_logs(path)` | file path | exact keys `messages_in`, `messages_out`, `tool_calls`, `tool_errors`, `blocked`, `refunds_approved`, `refunds_rejected`, `errors`; missing file gives all zeros | L7 |
| `TOOL_NAMES` | — | `["get_order", "find_products", "check_refund", "issue_refund", "create_ticket"]` | R24 |
| `build_agent(model, store, checkpointer=None, log_path="logs/copilot.jsonl")` | model, store, optional checkpointer, log path | compiled LangChain agent with the 5 tools, instructions, logging and (from Feature 3) guardrails; uses `InMemorySaver` when checkpointer is None | R24 to R29, S6 |
| `get_order(order_id: str)` | order ID | order text (JSON) or "not found" | R2, R24 |
| `find_products(query: str)` | search text | up to 5 products as text | R6, R24 |
| `check_refund(order_id: str, sku: str, reason: str)` | ID, SKU, reason | eligible, amount, message as text | R7 to R13, R24 |
| `issue_refund(order_id: str, sku: str, reason: str)` | ID, SKU, reason | refund ID and amount, or the error, as text | R14, R24 |
| `create_ticket(summary: str, category: str, priority: str, order_id: str = "")` | ticket fields | ticket number or error as text | R15 to R17, R24 |
| CLI `chat` | terminal input | runs the agent and prints tool steps, reply, `new`, `exit` | R26, R27 |
| CLI `logs` | `--last N` | prints summary or last lines | L7, L8 |

Implementation notes:
- Tools are LangChain tools with clear docstrings (what it does, when to use it, each input) and exact input names from the contract. Each calls the store method of the same name and returns text (for example `json.dumps`).
- Each tool wraps its store call in try/except: on an error it returns a safe error text and logs an `error` event and a `tool_call` line with `ok: false`; it never raises out of the tool (R28; `ToolErrorMiddleware` is added in Feature 3).
- Tool timing and logging: use a `wrap_tool_call` middleware hook (LangChain 1.x `AgentMiddleware`) around each tool call; record `time.perf_counter()`, write `tool_call` with `tool`, masked `args`, `ok`, `ms`. Arguments are passed through `log_event` so masking applies.
- Logging the chat turn: use `before_agent` and `after_agent` middleware hooks inside `build_agent` (run once per invocation) to write `message_in` before the agent runs and `message_out` after it returns, with `thread_id` from the LangGraph config. This keeps tests of the built agent covered without going through the CLI. (Hooks verified in LangChain 1.x docs: `before_agent`, `before_model`, `after_model`, `after_agent`, `wrap_model_call`, `wrap_tool_call`; `before_*` run first-to-last and `after_*` run last-to-first.)
- Instructions: read `data/policies.md` and build a system prompt with the policies plus the R25 behaviours and tool guidance. (Security lines and the secret reference are added in Feature 3, G5.)
- Memory: pass `checkpointer` to `create_agent`; callers invoke with `config={"configurable": {"thread_id": ...}}`. Each CLI `new` creates a new UUID chat ID.
- CLI chat: read a line with `input()`; `exit` stops; `new` picks a new chat ID and says so; otherwise log `message_in`, invoke the agent, print each tool call step as it appears in the returned messages, then print the final reply and log `message_out`. No streaming of the model's tokens. Use `try/except KeyboardInterrupt/EOFError` to stop cleanly.
- `summarize_logs`: read line by line, skip blank lines, count `message_in`, `message_out`, `tool_call`, `tool_call` with `ok` false as `tool_errors`, `guardrail_blocked` plus `prompt_leak_blocked` as `blocked`, `approval` with `tool == "issue_refund"` and decision in (`approve`, `auto`) as `refunds_approved`, decision `reject` as `refunds_rejected`, lines with level `ERROR` as `errors`.
- `mask_pii` is reused from `safety.py`; recursion covers dicts and lists (keys stay the same, string values are masked).

## 5. Screens
- `uv run python -m copilot.cli chat`:
  ```
  QuickBasket support chat. Type 'new' for a new chat, 'exit' to stop.
  You > Where is order qb1005?
    tool: get_order({"order_id": "QB-1005"})
  Copilot > Order QB-1005 is out for delivery...
  You > exit
  ```
- `uv run python -m copilot.cli logs` prints the summary counts.
- `uv run python -m copilot.cli logs --last 20` prints the last 20 events as readable lines like `2026-12-21 14:05:09 INFO message_in [3f2a] Where is QB-1001?`.

## 6. Test plan
| Test name | Checks criterion | Test file |
|---|---|---|
| test_L1a_log_event_writes_one_json_line | L1-a, L1-b folder created | tests/test_logs.py |
| test_L2a_line_has_time_level_event_thread_id | L2-a | tests/test_logs.py |
| test_L3a_event_levels_follow_table | L3-a | tests/test_logs.py |
| test_L4a_pii_masked_in_text_dict_and_list | L4-a | tests/test_logs.py |
| test_L4b_text_cut_at_500_and_no_api_key | L4-b | tests/test_logs.py |
| test_L5a_tool_call_has_tool_args_ok_ms | L5-a | tests/test_logs.py |
| test_L7a_summary_counts_all_fields | L7-a | tests/test_logs.py |
| test_L7b_missing_log_gives_zeros | L7-b | tests/test_logs.py |
| test_L8a_cli_logs_and_last_lines | L8-a | tests/test_logs.py |
| test_R24a_tool_names_and_tools_exact | R24-a | tests/test_agent.py |
| test_R24b_tools_call_store_and_return_text | R24-b to R24-e | tests/test_agent.py |
| test_R25a_instructions_include_policies_and_behaviour | R25-a | tests/test_agent.py |
| test_R26a_same_chat_remembers_earlier_messages | R26-a | tests/test_agent.py |
| test_R26b_different_chats_share_nothing | R26-b | tests/test_agent.py |
| test_R27a_cli_shows_tool_step_new_and_exit | R26-c, R27-a, R27-b | tests/test_agent.py |
| test_R28a_tool_error_does_not_crash_chat | R28-a | tests/test_agent.py |
| test_R29a_agent_uses_passed_model_not_real_model | R29-a | tests/test_agent.py |
| test_L5b_agent_logs_message_in_out_and_tool_call | L5-a | tests/test_agent.py |

## 7. Risks
- **Fake model protocol:** scripted replies must work with `create_agent` (tool calls, message history, `bind_tools`). Check the official LangChain 1.x docs.
- **Tool error flow:** a raising tool can stop the graph by default; catch inside the tool now and confirm in Feature 3 that `ToolErrorMiddleware` covers the same case.
- **Logging duplication:** CLI and middleware must not both log `message_in`/`message_out` for the same turn; log in one place only.
- **Masking nested values:** `args` may hold dicts or lists; recursion must not alter non-string values.
- **Thread IDs:** memory only works when the same `thread_id` is passed on each invoke; `new` must change it.
