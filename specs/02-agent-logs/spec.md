# Spec: Support chat agent and logs

- Feature: 02 Support chat agent and logs
- Status: Checked

> A spec says WHAT and WHY. No code, file names or libraries.

## 1. Goal
Support staff need a terminal chat that answers customers using real store data through five tools, remembers the current chat, and records every event in one privacy-safe log file. A manager can then see a summary and recent log lines without reading raw data.

## 2. User stories
- As support staff, I want to send a customer message and see which store tools the copilot uses, so that I can trust the answer comes from real data.
- As a customer, I want the copilot to remember my chat, reply in my language and never invent order facts, so that the conversation feels helpful.
- As a manager, I want one readable log and a summary of events, so that I can spot attacks and count refunds without storing personal data.

## 3. Rules
- **R24:** The copilot has exactly these 5 tools:
  - `get_order` — looks up an order (R1 to R4); no staff approval.
  - `find_products` — searches products (R6); no staff approval.
  - `check_refund` — says if an item can be refunded and how much (R7 to R13); no staff approval.
  - `issue_refund` — pays a refund for one item line (R14); needs staff approval (G8).
  - `create_ticket` — creates a ticket for staff (R15 to R17); no staff approval.
- **R25:** Its instructions include the store policies (`data/policies.md`) and how to behave: use tools for every order fact and never invent one; check a refund before promising it; reply in the customer's language (English, Urdu or Roman Urdu); talk only about QuickBasket; create a ticket when it cannot solve a problem.
- **R26:** It remembers earlier messages in the same chat. Different chats share nothing. Staff can start a new chat at any time.
- **R27:** Staff chat with it in the terminal. While it works, it shows which tools it is using. The reply appears only after all safety checks have run. Typing `new` starts a new chat; `exit` ends.
- **R28:** If a tool breaks (an error), the copilot apologises, offers a ticket, and the chat continues. It never crashes.
- **R29:** The AI model is chosen in the settings, never written in the code. The API key is never in the code.
- **L1:** Everything goes into one log file, one line per event, in JSON Lines.
- **L2:** Every line has the time, a level (`INFO`, `WARNING` or `ERROR`), the event name and the chat's ID.
- **L3:** Events and levels:

  | Event | When | Level |
  |---|---|---|
  | `message_in` | A customer message arrives | INFO |
  | `message_out` | The copilot replies (also with the blocked-message reply) | INFO |
  | `tool_call` | A tool runs | INFO |
  | `approval` | Staff approve or reject a refund | INFO |
  | `guardrail_blocked` | A customer message is blocked | WARNING |
  | `prompt_leak_blocked` | A reply is blocked | WARNING |
  | `chat_flagged` | A chat is flagged after 3 blocks | WARNING |
  | `error` | Something breaks | ERROR |

- **L4:** Personal data is hidden in every line (R5 labels). The API key is never logged. Message text is cut to at most 500 characters.
- **L5:** For each tool call we see the tool, its inputs, whether it worked and how long it took.
- **L6:** Staff decisions are logged: approve or reject, and the reason.
- **L7:** A summary counts: messages in, messages out, tool calls, tool errors, blocked messages (both kinds), refunds approved, refunds rejected, errors.
- **L8:** Staff can see the summary, and the last few log lines in an easy-to-read form, from the terminal.

## 4. Acceptance criteria
- **R24-a:** Given the agent is built, then its tool names are exactly `get_order`, `find_products`, `check_refund`, `issue_refund`, `create_ticket` in that order.
- **R24-b:** Given `get_order` with `order_id`, when called, then the model receives the order text or "not found".
- **R24-c:** Given `find_products` with `query`, when called, then the model receives up to 5 products.
- **R24-d:** Given `check_refund` with `order_id`, `sku`, `reason`, when called, then the model receives eligible, amount and message.
- **R24-e:** Given `create_ticket` with summary, category, priority and optional order ID, when called, then the model receives the ticket number or the error.
- **R24-f:** Given `issue_refund` is requested, then staff approval happens before the tool runs (tested in Feature 3, G8).
- **R25-a:** Given the agent is built, when the model receives the system instructions, then they contain the policy text (for example the delivery fee and refund rules) and these behaviours: use tools for every order fact, never invent facts, check a refund before promising it, reply in English, Urdu or Roman Urdu, talk only about QuickBasket, create a ticket when it cannot solve a problem.
- **R26-a:** Given a chat has an earlier exchange, when a second message arrives in the same chat, then the model receives the earlier messages too.
- **R26-b:** Given two different chats, when each sends a message, then one chat's messages never appear in the other.
- **R26-c:** Given staff type `new` in the chat, then the next message starts a fresh chat with no earlier messages.
- **R27-a:** Given staff type a message, then tool names are shown while it works and the final reply is printed only after the run finishes.
- **R27-b:** Given staff type `exit`, then the chat ends; `new` keeps the chat open with a new chat.
- **R28-a:** Given a tool raises an error, when the copilot runs, then it does not crash, the tool result is an error, the copilot apologises and offers a ticket, and the next message still works.
- **R29-a:** Given the agent is built with a fake model, then no real model is created and no key is read; `MODEL` comes from settings and no model name or API key is written in code.
- **L1-a:** Given one event is logged, then the file has exactly one valid JSON object per line.
- **L2-a:** Given a log line, then it has `time` in ISO form, `level` in `INFO`/`WARNING`/`ERROR`, `event`, and `thread_id` when it belongs to a chat.
- **L3-a:** Given events happen, then each event name is logged with its level from the table.
- **L4-a:** Given text with phone, CNIC, email or card number, when logged (top level, inside a dict or inside a list), then the value shows the R5 label instead.
- **L4-b:** Given a log record, then the API key never appears and message text is at most 500 characters.
- **L5-a:** Given a tool runs, then its `tool_call` line has `tool`, `args` (masked), `ok` (true or false) and `ms` (milliseconds).
- **L6-a:** Given staff approve or reject, then the `approval` line has `tool`, `decision` (`approve`, `reject` or `auto`) and `reason` (full flow tested in Feature 3).
- **L7-a:** Given a log file with mixed events, when summarized, then it returns exactly `messages_in`, `messages_out`, `tool_calls`, `tool_errors`, `blocked`, `refunds_approved`, `refunds_rejected`, `errors` with the right counts.
- **L7-b:** Given the log file does not exist, when summarized, then every count is 0.
- **L8-a:** Given `logs` is run, then the summary is printed; given `logs --last 20`, then the last 20 lines are printed in a readable form with time, level and event.
- **L8-b:** Given a log folder is missing, when an event is logged, then the folder is created.

## 5. Edge cases
- A message of exactly 500 characters is kept; 501 is cut to 500.
- Tool inputs can hold nested dicts or lists with personal data; all are masked.
- Missing log file or empty log file gives zeros, not an error.
- A tool error is an `error` line, a failed `tool_call` line with `ok` false, and the chat continues.
- `new` starts a new chat ID; old chat lines stay in the same log file under their own IDs.
- Two chats at once share neither history nor store state.
- End of input (Ctrl-D) ends the chat like `exit`.

## 6. Not included
- Guardrail checks before and after the model (Feature 3).
- Staff approval UI and approvals (Feature 3).
- Saving chats or logs after the program closes.
- Sending replies word by word while the model writes (the full reply waits for safety checks).

## 7. Questions and client answers
| Question | Client's answer |
|---|---|
| Which tools does the copilot have? | Exactly the 5 listed in R24. |
| Are tool results text or Python objects? | Text for the model (for example JSON). |
| Do chats survive a restart? | No, in-memory only. |
| Where do logs go? | `logs/copilot.jsonl` or the log path given to the agent. |
| Should the reply stream while the model writes? | No; show tool steps while working, print the reply at the end. |

## 8. Change log
- v1 (2026-12-18): first version, from CLIENT-BRIEF.md R24 to R29 and L1 to L8.
