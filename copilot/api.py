"""FastAPI backend for the QuickBasket copilot."""

from __future__ import annotations

import threading
from typing import Any

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.types import Command
from pydantic import BaseModel

from copilot.agent import build_agent
from copilot.config import get_model
from copilot.logs import summarize_logs
from copilot.store import Store

DEFAULT_LOG_PATH = "logs/copilot.jsonl"


class ChatRequest(BaseModel):
    thread_id: str
    message: str


class ApproveRequest(BaseModel):
    thread_id: str
    decision: str
    reason: str = ""


def _message_text(message: Any) -> str:
    content = getattr(message, "content", message)
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts = []
        for block in content:
            if isinstance(block, str):
                parts.append(block)
            elif isinstance(block, dict):
                parts.append(str(block.get("text", "")))
        return "".join(parts)
    return "" if content is None else str(content)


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
            args = action.get("args") or {}
            matched = None
            for call in remaining_calls:
                if call.get("name") == name and call.get("args") == args:
                    matched = call
                    break
            if matched is None:
                for call in remaining_calls:
                    if call.get("name") == name:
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
                    "name": name,
                    "order_id": args.get("order_id"),
                    "sku": args.get("sku"),
                    "reason": args.get("reason"),
                    "amount": amount,
                    "args": args,
                    "tool_call_id": tool_call_id,
                }
            )
    return approvals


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
        public_approvals = [
            {key: value for key, value in item.items() if key != "tool_call_id"}
            for item in approvals
        ]
        first = public_approvals[0]
        return {
            "thread_id": thread_id,
            "status": "approval_required",
            "reply": None,
            "needs_approval": True,
            "approval": first,
            "pending_approval": first,
            "pending_approvals": public_approvals,
        }
    workspace.pending.pop(thread_id, None)
    reply = ""
    for message in reversed(result.get("messages", [])):
        if getattr(message, "type", None) == "ai":
            reply = _message_text(message)
            break
    return {
        "thread_id": thread_id,
        "status": "ok",
        "reply": reply,
        "needs_approval": False,
        "approval": None,
        "pending_approval": None,
        "pending_approvals": [],
    }


def _pending_list(workspace: _Workspace) -> list[dict[str, Any]]:
    items = []
    for thread_id, entry in workspace.pending.items():
        for approval in entry["approvals"]:
            item = {
                key: value
                for key, value in approval.items()
                if key != "tool_call_id"
            }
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

    @app.get("/health")
    def health():
        return {"ok": True}

    @app.post("/chat")
    def chat(request: ChatRequest):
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
        decision = request.decision.strip().lower()
        if decision in {"approve", "approved"}:
            normalized = "approve"
        elif decision in {"reject", "rejected"}:
            normalized = "reject"
        else:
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
            if normalized == "approve":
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
            except Exception as exc:
                raise HTTPException(
                    status_code=400,
                    detail=f"Could not resume chat: {exc}",
                ) from exc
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


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("copilot.api:app", host="127.0.0.1", port=8000)
