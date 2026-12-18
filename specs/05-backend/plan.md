# Plan: Backend API (FastAPI)

- Spec: specs/05-backend/spec.md

> A plan says HOW. Do not add new rules here. If a rule is missing, add it to the spec first.

## 1. Approach
Add a small FastAPI module that wraps the existing `Store`, `summarize_logs` and `build_agent`. One app instance holds its own store, agent (with in-memory checkpointer), log path and pending approvals. Build the app lazily so importing the module never needs a real API key and tests can inject the fake model and a fresh store.

## 2. Files
| File | New or changed | What it does |
|---|---|---|
| copilot/api.py | new | `create_app`, module `app`, request models and endpoints |
| tests/test_api.py | new | FastAPI TestClient tests with the fake model |
| pyproject.toml, uv.lock | changed | add `fastapi` and `uvicorn`; add `httpx` to dev group |
| README.md | changed | ticks Bonus: backend and shows how to run it |
| specs/05-backend/* | new | spec, plan, tasks |

## 3. Data
Request bodies:
```json
POST /chat    {"thread_id": "chat-1", "message": "Where is order QB-1005?"}
POST /approve {"thread_id": "chat-1", "decision": "approve", "reason": "Customer sent a photo"}
```
Responses:
```json
// normal reply
{"thread_id": "chat-1", "status": "ok", "reply": "Your order QB-1005 is ...", "needs_approval": false, "approval": null, "pending_approvals": []}
// refund waiting for staff
{"thread_id": "chat-1", "status": "approval_required", "reply": null, "needs_approval": true,
 "approval": {"tool": "issue_refund", "order_id": "QB-1001", "sku": "F-102", "reason": "damaged", "amount": 520, "args": {...}},
 "pending_approvals": [...]}
```
GET endpoints return:
- `GET /refunds` → JSON list from `store.list_refunds()`
- `GET /tickets` → JSON list from `store.list_tickets()`
- `GET /logs/summary` → JSON object from `summarize_logs(log_path)`
- `GET /pending_approvals` → JSON list of waiting approvals across threads

## 4. Functions
| Function | Input | Output | Rules |
|---|---|---|---|
| `create_app(model=None, store=None, log_path="logs/copilot.jsonl")` | optional injected model/store/log path | FastAPI app whose own workspace holds a store, agent, checkpointer, pending approvals and log path | B1, B6, B7 |
| `POST /chat` | `ChatRequest` `thread_id`, `message` | reply response or approval-required response; logs message and guardrails via the agent | B1, B4, B5 |
| `POST /approve` | `ApproveRequest` `thread_id`, `decision`, `reason` | continuation reply or next approval request; maps pending tool_call_id to `approval_reasons` for logging | B2, B4 |
| `GET /refunds` | — | `store.list_refunds()` | B3 |
| `GET /tickets` | — | `store.list_tickets()` | B3 |
| `GET /logs/summary` | — | `summarize_logs(log_path)` | B3 |
| `GET /pending_approvals` | — | list of pending approval details for the staff panel | B7 |

Implementation notes:
- Module-level `app = create_app()` for `uvicorn copilot.api:app`, with no model/store created until the first request. `create_app` accepts a fake model and a temp store/log path for tests; `get_model()` is only looked up lazily from `copilot.api` so tests/monkeypatch can control it.
- `_Workspace` holds `model`, `store`, `log_path`, `agent`, `pending` dict keyed by `thread_id`, and a `threading.Lock` around agent invokes. No module-level mutable data.
- Pending approval extraction: read `result["__interrupt__"]` action requests, match them to the last AI message's `tool_calls` by name and args to keep the `tool_call_id`, compute amount with `store.check_refund(order_id, sku, reason)` (fallback 0 on error), and store them in `workspace.pending[thread_id]`.
- On approve: build decisions list; for approve decisions set resume config `approval_reasons` mapping each pending `tool_call_id` to the request reason (the agent logs this in `approval`); for reject decisions pass `{"type": "reject", "message": reason}` (the agent parses the reason from the rejection message). Then `agent.invoke(Command(resume={"decisions": decisions}), config=...)`.
- If `/approve` is called with no pending approval for the thread, raise `HTTPException(409, "No pending approval for this thread")`. Invalid decision raises 400.
- Add CORS middleware for local React dev server origins (`http://localhost:5173`, `http://127.0.0.1:5173`) while keeping the API paths at root.
- Use request models with `thread_id`, `message`, `decision`, `reason`; JSON only.
- Add packages: `fastapi`, `uvicorn` runtime; `httpx` dev for TestClient.

## 5. Screens
No browser screen in this bonus; run with `uv run uvicorn copilot.api:app --reload` and call endpoints with `curl` or the FastAPI docs at `/docs`.

## 6. Test plan
| Test name | Checks criterion | Test file |
|---|---|---|
| test_B1a_chat_returns_reply_and_logs | B1-a | tests/test_api.py |
| test_B1b_chat_pauses_with_refund_details | B1-b, B7-a | tests/test_api.py |
| test_B1c_blocked_message_never_reaches_model | B1-c | tests/test_api.py |
| test_B2a_approve_pays_refund_and_logs_reason | B2-a, B3-a | tests/test_api.py |
| test_B2b_reject_pays_nothing_and_logs_reason | B2-b, B7-a | tests/test_api.py |
| test_B3a_refunds_tickets_and_log_summary_endpoints | B3-a | tests/test_api.py |
| test_B3b_missing_log_summary_is_zeros | B3-b | tests/test_api.py |
| test_B4a_pii_masked_before_model | B4-a | tests/test_api.py |
| test_B5a_memory_per_thread_and_isolation | B5-a | tests/test_api.py |
| test_B6a_fake_model_no_real_key | B6-a | tests/test_api.py |
| test_additional_approval_edge_cases | B2-b, B5 | tests/test_api.py |

## 7. Risks
- `TestClient` requires `httpx`; keep it in the dev dependency group so production installs do not need it.
- HITL interrupts include action requests without call IDs; matching by name+args against the last AI tool calls keeps approval log reasons keyed correctly (same pattern as the CLI fix).
- Two apps must never share stores; keep all state inside each app's workspace.
