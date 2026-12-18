# Plan: Store tools and privacy

- Spec: specs/01-store-tools/spec.md

> A plan says HOW. Do not add new rules here. If a rule is missing, add it to the spec first.

## 1. Approach
Set up the uv project with Python 3.12 or 3.13 and the LangChain 1.x packages. Put every rule in plain Python with no AI and no screen code: `config.py` for settings, `safety.py` for masking, `store.py` for orders, products, refunds and tickets. Write a scripted fake chat model in `tests/fakes.py` so setup and later features never touch the network. Write the tests for R1 to R18 first, then build each function until they pass.

## 2. Files
| File | New or changed | What it does |
|---|---|---|
| pyproject.toml, uv.lock | new | uv project: langchain 1.7+, langgraph, langchain-openai, python-dotenv; pytest as dev dependency |
| copilot/__init__.py | new | marks `copilot` as a package |
| copilot/config.py | new | `get_model()` and `store_today()`; reads `.env`; retries and rate limiter; `python -m copilot.config` makes one real call and prints the reply |
| copilot/safety.py | new | `mask_pii(text)` with the R5 patterns (`check_input` is added in Feature 3) |
| copilot/store.py | new | `normalize_order_id(text)` and the `Store` class (orders, products, refunds, tickets) |
| tests/fakes.py | new | scripted fake chat model: accepts `bind_tools`, records every message list, returns scripted text or tool calls, returns scripted structured output for triage later; no network |
| tests/test_setup.py | new | S7 setup tests: data files load, fake model works in an agent calling one tool, settings read from env |
| tests/test_store.py | new | tests for R1 to R18 |
| .env.example, .gitignore | given | settings template and ignore rules |

## 3. Data
`store.get_order` result:
```json
{"order_id": "QB-1001", "customer_name": "Ayesha Siddiqui", "phone": "0300-*****67",
 "area": "Gulshan-e-Iqbal", "note": "", "status": "delivered",
 "placed_on": "2026-12-19", "delivered_on": "2026-12-20",
 "items": [{"sku": "F-102", "name": "Fresh milk (1 litre)", "category": "fresh",
            "qty": 2, "price": 260, "line_total": 520},
           {"sku": "G-201", "name": "Basmati rice (5 kg)", "category": "grocery",
            "qty": 1, "price": 2350, "line_total": 2350}],
 "delivery_fee": 150, "total": 3020}
```
Per-instance state inside `Store` (starts empty, never shared):
```json
{"tickets": [{"ticket_id": "T-0001", "summary": "Parcel late", "category": "delivery_problem",
              "priority": "high", "order_id": "QB-1005"}],
 "refunds": [{"refund_id": "RF-0001", "order_id": "QB-1001", "sku": "F-102",
              "reason": "damaged", "amount": 520}]}
```
`today` comes from the `today` argument, or `store_today()` when it is `None`.

## 4. Functions
| Function | Input | Output | Rules |
|---|---|---|---|
| `mask_pii(text)` | any text | same text with `[PHONE]`, `[CNIC]`, `[EMAIL]`, `[CARD]` | R4, R5 |
| `normalize_order_id(text)` | text in any form | `"QB-1001"` or `None` | R1 |
| `store_today()` | — | `"2026-12-21"` text | S4 |
| `get_model()` | — | chat model named in `MODEL` (for example `openai:gpt-4.1-mini`), with retries and rate limiter, temperature not set; clear error if `OPENAI_API_KEY` or model is missing | S4 |
| `Store(data_dir="data", today=None)` | data folder, date text | store with its own empty tickets and refunds | R18, S4 |
| `store.get_order(order_id)` | order ID in any form | order dict (R2) or `None` | R1 to R4 |
| `store.find_products(query)` | text | list of at most 5 dicts with `sku`, `name`, `category`, `price`, `in_stock` | R6 |
| `store.check_refund(order_id, sku, reason)` | ID, SKU, reason | `{"eligible": bool, "amount": int, "message": str}`; amount 0 when not eligible | R7 to R13 |
| `store.issue_refund(order_id, sku, reason)` | ID, SKU, reason | `{"ok": True, "refund_id": "RF-0001", "amount": int}` or `{"ok": False, "error": str}` | R14 |
| `store.create_ticket(summary, category, priority, order_id=None)` | ticket fields | `{"ok": True, "ticket_id": "T-0001"}` or `{"ok": False, "error": str}` | R15 to R17 |
| `store.list_tickets()` | — | list of `ticket_id`, `summary`, `category`, `priority`, `order_id` | R15 to R18 |
| `store.list_refunds()` | — | list of `refund_id`, `order_id`, `sku`, `reason`, `amount` | R14, R18 |

Implementation notes:
- Masking order in `mask_pii`: email, CNIC and 16-digit card before phone, so a card is never partly matched as a phone; then phone. Do not alter text outside matches.
- `get_order`: mask the phone with the R3 format (first 4 digits + `-` + five `*` + last 2 digits); run `mask_pii` on `note`; enrich each item with product `name` and `category` and compute `line_total = qty * price`.
- Refund check order: normalize ID and reason, find order, delivered check, SKU in order, reason in list, category/reason table, days from `delivered_on` against `today` (fresh 1, others 7), line not already refunded; amount is `qty * price` only.
- `issue_refund` calls the same checks again, then assigns the next `RF-%04d` number only when accepted.
- Tickets: validate summary length 1..200, category and priority in the lists, optional order ID normalized and found, then assign `T-%04d`.

## 5. Screens
No screen in Feature 1. Hand check: `uv run python -m copilot.config` prints one real model reply. It needs `.env`; tests never call it.

## 6. Test plan
| Test name | Checks criterion | Test file |
|---|---|---|
| test_S7a_data_loads_25_orders_and_20_products | S7 | tests/test_setup.py |
| test_S7b_fake_model_calls_one_tool_inside_agent | S7, S6 | tests/test_setup.py |
| test_S7c_settings_are_read_from_environment | S7, S4 | tests/test_setup.py |
| test_R1a_normalizes_qb1001 / _b_space / _c_hash_lower / _d_rejects_bad_ids | R1-a to R1-d | tests/test_store.py |
| test_R2a_get_order_returns_full_order_with_items / _b_unknown_returns_none | R2-a, R2-b | tests/test_store.py |
| test_R3a_phone_is_masked_first4_last2 | R3-a | tests/test_store.py |
| test_R4a_note_pii_is_masked / _b_plain_note_unchanged | R4-a, R4-b | tests/test_store.py |
| test_R5a_phone_forms_masked / _b_cnic / _c_email / _d_card / _e_non_pii_unchanged | R5-a to R5-e | tests/test_store.py |
| test_R6a_search_by_name_part / _b_sku_case_insensitive / _c_max_5 / _d_empty_query | R6-a to R6-d | tests/test_store.py |
| test_R7a_not_delivered_refused / _b_cancelled_refused / _c_delivered_eligible | R7-a to R7-c | tests/test_store.py |
| test_R8a_sku_case_insensitive / _b_sku_missing_refused | R8-a, R8-b | tests/test_store.py |
| test_R9a_reason_normalized / _b_unknown_reason_refused | R9-a, R9-b | tests/test_store.py |
| test_R10a_to_f_category_reason_table | R10-a to R10-f | tests/test_store.py |
| test_R11a_fresh_day_1_ok / _b_fresh_day_2_late / _c_day_7_ok / _d_day_8_late | R11-a to R11-d | tests/test_store.py |
| test_R12a_amount_qty_times_price / _b_delivery_fee_never_refunded | R12-a, R12-b | tests/test_store.py |
| test_R13a_line_refunded_once | R13-a | tests/test_store.py |
| test_R14a_issue_returns_id_and_amount / _b_refusal_uses_no_number / _c_rechecks_rules / _d_numbers_sequential | R14-a to R14-d | tests/test_store.py |
| test_R15a_summary_length_limits / _b_unknown_order_refused / _c_bad_category_or_priority_refused | R15-a to R15-c | tests/test_store.py |
| test_R16a_all_categories_and_priorities_accepted | R16-a | tests/test_store.py |
| test_R17a_ticket_numbers_sequential | R17-a | tests/test_store.py |
| test_R18a_stores_do_not_share_state | R18-a | tests/test_store.py |

## 7. Risks
- **PII regex order:** a 16-digit card can contain an 11-digit phone-like run; mask card/CNIC before phone. Test a card that starts with `03`.
- **Date maths:** use `datetime.date.fromisoformat`; compute `(today - delivered_on).days`. Test day 0, day 7 and day 8.
- **Data path:** `Store(data_dir="data")` is called from the project root; tests also pass the real data folder.
- **Fake model protocol:** LangChain's `GenericFakeChatModel` cannot call tools inside `create_agent`; the custom fake must accept `bind_tools` and return `AIMessage` tool calls in the shape `create_agent` expects. Check the official LangChain 1.x docs and the `test_S7b` test.
- **Python version:** the laptop has Python 3.14; pin `requires-python` to 3.12/3.13 so uv chooses a supported version. The model provider is OpenAI (`langchain-openai`, `OPENAI_API_KEY`, `MODEL=openai:gpt-4.1-mini`).
