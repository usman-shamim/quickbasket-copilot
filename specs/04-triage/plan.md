# Plan: Ticket triage

- Spec: specs/04-triage/spec.md

> A plan says HOW. Do not add new rules here. If a rule is missing, add it to the spec first.

## 1. Approach
Put the Pydantic shape and plain-Python rule adjustments in `copilot/triage.py`. The model fills the shape once with structured output; Python then normalizes the order ID and enforces safety, legal and summary rules. The same entry point applies the blocked-input and PII handling specified in the feature spec. Expose it through `copilot.cli triage "message"`, add tests with the scripted fake model, and add triage category scoring to the eval runner.

## 2. Files
| File | New or changed | What it does |
|---|---|---|
| copilot/triage.py | new | `TicketTriage`, `apply_priority_rules`, `triage_message` |
| copilot/cli.py | changed | `triage "message"` subcommand printing the result |
| evals/run_evals.py | changed | runs triage on the support cases, scores category and writes the triage score |
| tests/test_triage.py | new | R19 to R23 tests with the fake model |
| README.md | changed | ticks Bonus: ticket triage and adds the triage eval score |
| evals/results.md | changed | regenerated with the triage score and categories |

## 3. Data
`TicketTriage` example:
```json
{"category": "product_question", "priority": "normal", "language": "roman_urdu",
 "order_id": null, "summary": "Asking if basmati rice is available", "needs_human": false}
```
CLI output: the same fields printed as JSON.

## 4. Functions
| Function | Input | Output | Rules |
|---|---|---|---|
| `TicketTriage` | — | Pydantic model with exact fields `category`, `priority`, `language`, `order_id` (default None), `summary`, `needs_human` and the allowed values | R19 |
| `apply_priority_rules(triage, text)` | a `TicketTriage` and the customer's message | a new `TicketTriage` after R20 to R23 in plain Python | R20, R21, R22, R23 |
| `triage_message(text, model)` | message and a chat model | a `TicketTriage`; calls `model.with_structured_output(TicketTriage)` once, then `apply_priority_rules` | R19, R20 to R23 |
| CLI `triage "message"` | one message | prints the triage result | R19 |

Implementation notes:
- Use `Literal` types for category, priority and language so Pydantic rejects invalid values.
- Order ID: normalize the model's `order_id` with `normalize_order_id`; if it is none or invalid, search the message with a regex for `#?\s*[Qq][Bb][\s-]?\d{4}` and normalize the first match; otherwise None.
- Whole-word matches for safety and legal words with case-insensitive regex and collapsed whitespace; "shocked" must not match "shock".
- Safety word present sets priority `urgent` and `needs_human` True. Legal word present raises `low`/`normal` to `high` and sets `needs_human` True; `high`/`urgent` unchanged.
- Summary: replace runs of whitespace with one space, strip, cut to 120 characters.
- `triage_message` sends the message with a short system instruction into the structured runnable and validates dict results into `TicketTriage` if needed.
- CLI `command_triage(message, model=None)` uses the model argument or `get_model()` and prints `json.dumps(result.model_dump(), ensure_ascii=False, indent=2)`.
- Evals: for each case run `triage_message(case["message"], model)`; pass when `result.category` is in `case["categories"]`; add the triage score and category column to `evals/results.md` and print it.

## 5. Screens
Terminal command `uv run python -m copilot.cli triage "The kettle gave a shock!"` prints the six fields; the staff reads the JSON.

## 6. Test plan
| Test name | Checks criterion | Test file |
|---|---|---|
| test_R19a_ticket_triage_fields_and_allowed_values | R19-a | tests/test_triage.py |
| test_R19b_triage_message_calls_structured_output_once | R19-b | tests/test_triage.py |
| test_R19c_cli_triage_prints_result | R19-c | tests/test_triage.py |
| test_R19d_triage_message_returns_scripted_result | R19-d | tests/test_triage.py |
| test_R20a_order_id_normalized | R20-a | tests/test_triage.py |
| test_R20b_order_id_found_in_message_when_missing | R20-b, R20-c | tests/test_triage.py |
| test_R20d_no_order_id_stays_none | R20-d | tests/test_triage.py |
| test_R21a_safety_words_make_urgent_and_need_human | R21-a | tests/test_triage.py |
| test_R21b_shocked_is_not_a_whole_safety_word | R21-b | tests/test_triage.py |
| test_R22a_legal_words_make_at_least_high_and_need_human | R22-a | tests/test_triage.py |
| test_R22b_normal_message_keeps_priority | R22-b | tests/test_triage.py |
| test_R23a_summary_truncated_to_120 | R23-a | tests/test_triage.py |
| test_R23b_summary_is_one_line | R23-b | tests/test_triage.py |

## 7. Risks
- Structured output differs between real models and the fake: the fake returns scripted `TicketTriage` objects from `structured_responses`; the real model uses `with_structured_output(TicketTriage)`.
- Whole-word regex must not match "shocked", "fireman" or "sickly"; test those.
- Evals add 12 real structured-output calls; rate limiter keeps the pace and the run is done once.
