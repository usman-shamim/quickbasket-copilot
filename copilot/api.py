"""FastAPI backend for the QuickBasket copilot."""

from __future__ import annotations

import threading
from typing import Any

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.types import Command
from pydantic import BaseModel

from copilot.agent import _content_text, build_agent
from copilot.config import get_model
from copilot.logs import summarize_logs
from copilot.safety import mask_pii
from copilot.store import Store

DEFAULT_LOG_PATH = "logs/copilot.jsonl"


class ChatRequest(BaseModel):
    thread_id: str
    message: str


class ApproveRequest(BaseModel):
    thread_id: str
    decision: str
    reason: str


def _pending_tool_calls(result: dict[str, Any]) -> list[dict[str, Any]]:
    for message in reversed(result.get("messages", [])):
        calls = getattr(message, "tool_calls", None) or []
        if calls:
            return [call for call in calls if isinstance(call, dict)]
    return []


def _extract_approvals(result: dict[str, Any], store: Any) -> list[dict[str, Any]]:
    approvals: list[dict[str, Any]] = []
    remaining_calls = _pending_tool_calls(result)
    for interrupt in result.get("__interrupt__") or []:
        value = getattr(interrupt, "value", None) or {}
        requests = (
            value.get("action_requests", []) if isinstance(value, dict) else []
        )
        for action in requests:
            if not isinstance(action, dict):
                continue
            name = action.get("name")
            raw_args = action.get("args")
            args = raw_args if isinstance(raw_args, dict) else {}
            match_args = raw_args if raw_args is not None else {}
            matched = None
            for call in remaining_calls:
                if call.get("name") == name and call.get("args") == match_args:
                    matched = call
                    break
            if matched is not None and matched in remaining_calls:
                remaining_calls.remove(matched)
            tool_call_id = action.get("id") or (matched or {}).get("id")
            amount = 0
            if name == "issue_refund":
                try:
                    check = store.check_refund(
                        str(args.get("order_id", "")),
                        str(args.get("sku", "")),
                        str(args.get("reason", "")),
                    )
                    amount = int((check or {}).get("amount", 0))
                except Exception:
                    amount = 0
            approvals.append(
                {
                    "tool": name,
                    "order_id": args.get("order_id"),
                    "sku": args.get("sku"),
                    "reason": args.get("reason"),
                    "amount": amount,
                    "args": args,
                    "tool_call_id": tool_call_id,
                }
            )
    return approvals


def _mask_public_value(value: Any) -> Any:
    if isinstance(value, str):
        return mask_pii(value)
    if isinstance(value, dict):
        return {
            mask_pii(key) if isinstance(key, str) else key: _mask_public_value(item)
            for key, item in value.items()
        }
    if isinstance(value, (list, tuple)):
        return [_mask_public_value(item) for item in value]
    return value


def _public_approval(approval: dict[str, Any]) -> dict[str, Any]:
    public = {key: value for key, value in approval.items() if key != "tool_call_id"}
    public["order_id"] = mask_pii(public.get("order_id"))
    public["sku"] = mask_pii(public.get("sku"))
    public["reason"] = mask_pii(public.get("reason"))
    public["args"] = _mask_public_value(public.get("args"))
    return public


def _validate_thread_id(thread_id: str) -> None:
    if mask_pii(thread_id) != thread_id:
        raise HTTPException(
            status_code=400,
            detail="thread_id must not contain personal data",
        )


class _Workspace:
    def __init__(self, model=None, store=None, log_path: str = DEFAULT_LOG_PATH):
        self.model = model
        self.store = store
        self.log_path = str(log_path)
        self._agent = None
        self.pending: dict[str, dict[str, Any]] = {}
        self.lock = threading.Lock()

    def get_store(self):
        if self.store is None:
            self.store = Store()
        return self.store

    def get_agent(self):
        if self._agent is None:
            if self.model is None:
                self.model = get_model()
            self._agent = build_agent(
                self.model,
                self.get_store(),
                checkpointer=InMemorySaver(),
                log_path=self.log_path,
            )
        return self._agent


def _response(thread_id: str, result: dict[str, Any], workspace: _Workspace):
    approvals = _extract_approvals(result, workspace.get_store())
    if approvals:
        workspace.pending[thread_id] = {
            "thread_id": thread_id,
            "approvals": approvals,
        }
        public_approvals = [_public_approval(item) for item in approvals]
        first = public_approvals[0]
        return {
            "thread_id": thread_id,
            "status": "approval_required",
            "reply": None,
            "needs_approval": True,
            "approval": first,
        }
    workspace.pending.pop(thread_id, None)
    reply = ""
    for message in reversed(result.get("messages", [])):
        if getattr(message, "type", None) == "ai":
            reply = _content_text(message)
            break
    return {
        "thread_id": thread_id,
        "status": "ok",
        "reply": reply,
        "needs_approval": False,
        "approval": None,
    }


def _pending_list(workspace: _Workspace) -> list[dict[str, Any]]:
    items = []
    for thread_id, entry in workspace.pending.items():
        for approval in entry["approvals"]:
            item = _public_approval(approval)
            item["thread_id"] = thread_id
            items.append(item)
    return items


def create_app(
    model=None,
    store=None,
    log_path: str = DEFAULT_LOG_PATH,
) -> FastAPI:
    """Create a FastAPI app with its own workspace, store and agent."""
    app = FastAPI(title="QuickBasket Support Copilot API", version="0.1.0")
    app.add_middleware(
        CORSMiddleware,
        allow_origins=[
            "http://localhost:5173",
            "http://127.0.0.1:5173",
        ],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    workspace = _Workspace(model=model, store=store, log_path=log_path)
    app.state.workspace = workspace

    @app.post("/chat")
    def chat(request: ChatRequest):
        _validate_thread_id(request.thread_id)
        with workspace.lock:
            agent = workspace.get_agent()
            config = {"configurable": {"thread_id": request.thread_id}}
            result = agent.invoke(
                {"messages": [{"role": "user", "content": request.message}]},
                config=config,
            )
            return _response(request.thread_id, result, workspace)

    @app.post("/approve")
    def approve(request: ApproveRequest):
        _validate_thread_id(request.thread_id)
        if request.decision not in {"approve", "reject"}:
            raise HTTPException(
                status_code=400, detail="decision must be approve or reject"
            )
        with workspace.lock:
            entry = workspace.pending.get(request.thread_id)
            if not entry:
                raise HTTPException(
                    status_code=409,
                    detail="No pending approval for this thread",
                )
            approvals = entry["approvals"]
            if request.decision == "approve":
                decisions = [{"type": "approve"} for _ in approvals]
                approval_reasons = {
                    item["tool_call_id"]: request.reason
                    for item in approvals
                    if item.get("tool_call_id")
                }
            else:
                decisions = [
                    {"type": "reject", "message": request.reason}
                    for _ in approvals
                ]
                approval_reasons = {}
            agent = workspace.get_agent()
            config = {
                "configurable": {
                    "thread_id": request.thread_id,
                    "approval_reasons": approval_reasons,
                }
            }
            try:
                result = agent.invoke(
                    Command(resume={"decisions": decisions}),
                    config=config,
                )
            except Exception:
                raise HTTPException(
                    status_code=400,
                    detail="Could not resume chat",
                ) from None
            return _response(request.thread_id, result, workspace)

    @app.get("/refunds")
    def refunds():
        return workspace.get_store().list_refunds()

    @app.get("/tickets")
    def tickets():
        return workspace.get_store().list_tickets()

    @app.get("/logs/summary")
    def logs_summary():
        return summarize_logs(workspace.log_path)

    @app.get("/pending_approvals")
    def pending_approvals():
        with workspace.lock:
            return _pending_list(workspace)

    return app


app = create_app()
