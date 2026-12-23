"""FastAPI backend for the QuickBasket copilot."""

from __future__ import annotations

import re
import secrets
import threading
from collections import deque
from pathlib import Path
from time import monotonic
from typing import Any

from fastapi import FastAPI, Header, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.types import Command
from pydantic import BaseModel

from copilot.agent import _content_text, build_agent
from copilot.config import _env, get_model, get_pinecone_index, help_min_score
from copilot.customer_agent import (
    build_customer_agent, chat_once, check_login, load_customers, open_customer_ticket,
)
from copilot.knowledge import HelpResult, HelpSearch
from copilot.logs import log_event, summarize_logs
from copilot.safety import BLOCKED_REPLY, check_input, mask_pii
from copilot.tickets import TicketDesk, detect_handover
from copilot.store import Store

DEFAULT_LOG_PATH = "logs/copilot.jsonl"


class ChatRequest(BaseModel):
    thread_id: str
    message: str


class ApproveRequest(BaseModel):
    thread_id: str
    decision: str
    reason: str


class LoginRequest(BaseModel):
    customer_id: str
    last4: str


class CustomerChatRequest(BaseModel):
    chat_id: str
    message: str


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


def create_staff_app(
    model: Any = None, store: Store | None = None, log_path: str = DEFAULT_LOG_PATH,
) -> FastAPI:
    """Create the local Phase 1 staff API."""
    app = FastAPI(title="QuickBasket Support Copilot API", version="0.1.0")
    app.add_middleware(
        CORSMiddleware, allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
        allow_credentials=True, allow_methods=["*"], allow_headers=["*"],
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


class _ConfiguredSearch:
    def __init__(self) -> None:
        self.searcher: HelpSearch | None = None

    def search(self, query: str) -> HelpResult:
        if self.searcher is None:
            try:
                self.searcher = HelpSearch(get_pinecone_index(), min_score=help_min_score())
            except Exception:
                return {"found": False, "results": [], "error": "Help center search is unavailable."}
        return self.searcher.search(query)


def create_app(
    model: Any = None,
    store: Store | None = None,
    desk: TicketDesk | None = None,
    search: Any = None,
    customers: dict[str, dict[str, Any]] | None = None,
    log_path: str = DEFAULT_LOG_PATH,
    frontend_origin: str | None = None,
    max_messages: int | None = None,
) -> FastAPI:
    """Create the customer API with injected or environment-backed services."""
    # Preserve the Phase 1 app factory calling pattern used by local staff tests.
    if model is not None and store is not None and all(
        value is None for value in (desk, search, customers, frontend_origin, max_messages)
    ):
        return create_staff_app(model, store, log_path)

    app = FastAPI(title="QuickBasket Customer API")
    web = Path(__file__).resolve().parent.parent / "web"
    app.mount("/assets", StaticFiles(directory=web / "assets"), name="customer-assets")

    @app.get("/", include_in_schema=False)
    def customer_web() -> FileResponse:
        return FileResponse(web / "index.html")

    origin = frontend_origin if frontend_origin is not None else _env().get("FRONTEND_ORIGIN", "")
    if origin:
        app.add_middleware(
            CORSMiddleware, allow_origins=[origin], allow_methods=["GET", "POST"],
            allow_headers=["Authorization", "Content-Type"],
        )
    records = customers if customers is not None else load_customers()
    tokens: dict[str, str] = {}
    failures: dict[str, deque[float]] = {}
    locks: dict[str, float] = {}
    turns: dict[str, deque[float]] = {}
    blocks: dict[str, int] = {}
    session_lock = threading.Lock()
    chat_lock = threading.Lock()
    agent = None
    db_path = _env().get("DB_PATH", "db/quickbasket.db")
    limit = max_messages if max_messages is not None else int(_env().get("MAX_MESSAGES_PER_10_MIN", "20"))
    if limit < 1:
        raise ValueError("MAX_MESSAGES_PER_10_MIN must be positive.")

    def get_desk() -> TicketDesk:
        nonlocal desk
        if desk is None:
            desk = TicketDesk(db_path, log_path=log_path)
        elif desk.log_path is None:
            desk.log_path = log_path
        return desk

    def customer_session(authorization: str | None) -> tuple[str, str]:
        scheme, _, token = (authorization or "").partition(" ")
        with session_lock:
            customer_id = tokens.get(token) if scheme.lower() == "bearer" else None
        if customer_id is None:
            raise HTTPException(401, "A valid session token is required.")
        return customer_id, token

    @app.get("/api/health")
    def customer_health() -> dict[str, str]:
        return {"status": "ok"}

    @app.post("/api/login")
    def customer_login(request: LoginRequest) -> dict[str, str]:
        customer_id = request.customer_id
        log_id = customer_id if re.fullmatch(r"C-[0-9]{1,8}", customer_id) else "[INVALID]"
        now = monotonic()
        with session_lock:
            if locks.get(customer_id, 0) > now:
                log_event(log_path, "rate_limited", level="WARNING", customer_id=log_id)
                raise HTTPException(429, "Too many login attempts. Please try again in 10 minutes.")
            if customer_id in locks:
                locks.pop(customer_id)
                failures.pop(customer_id, None)
            if not check_login(records, customer_id, request.last4):
                if log_id != "[INVALID]":
                    attempts = failures.setdefault(customer_id, deque())
                    while attempts and now - attempts[0] >= 600:
                        attempts.popleft()
                    attempts.append(now)
                    if len(attempts) >= 5:
                        locks[customer_id] = now + 600
                log_event(log_path, "login", level="WARNING", customer_id=log_id, ok=False)
                raise HTTPException(401, "Wrong customer ID or digits.")
            failures.pop(customer_id, None)
            token = secrets.token_urlsafe(32)
            tokens[token] = customer_id
        log_event(log_path, "login", customer_id=log_id, ok=True)
        customer = records[customer_id]
        return {"token": token, "customer_id": customer_id, "name": mask_pii(customer.get("name", "Customer"))}

    @app.post("/api/logout")
    def customer_logout(authorization: str | None = Header(default=None)) -> dict[str, bool]:
        customer_id, token = customer_session(authorization)
        with session_lock:
            tokens.pop(token, None)
        log_event(log_path, "logout", customer_id=customer_id)
        return {"ok": True}

    @app.get("/api/tickets")
    def customer_tickets(authorization: str | None = Header(default=None)) -> dict[str, Any]:
        customer_id, _ = customer_session(authorization)
        with chat_lock:
            return {"tickets": get_desk().for_customer(customer_id)}

    @app.post("/api/chat")
    def customer_chat(
        request: CustomerChatRequest, authorization: str | None = Header(default=None),
    ) -> dict[str, Any]:
        nonlocal agent, store, model
        customer_id, token = customer_session(authorization)
        if not re.fullmatch(r"[A-Za-z0-9_-]{1,100}", request.chat_id) or token in request.chat_id:
            raise HTTPException(400, "Invalid chat ID.")
        _validate_thread_id(request.chat_id)
        message = request.message.replace(token, "[REDACTED]")
        thread_id = f"{customer_id}:{request.chat_id}"
        fields = {"customer_id": customer_id, "thread_id": thread_id}
        with session_lock:
            now = monotonic()
            history = turns.setdefault(customer_id, deque())
            while history and now - history[0] >= 600:
                history.popleft()
            if len(history) >= limit:
                log_event(log_path, "rate_limited", level="WARNING", **fields)
                raise HTTPException(429, "Too many chat messages. Please try again later.")
            history.append(now)
        with chat_lock:
            response: dict[str, Any] = {"reply": "", "sources": [], "ticket": None}
            try:
                rule = check_input(message)
                reason = detect_handover(message) if rule is None else None
                if rule:
                    log_event(log_path, "message_in", text=message, chars=len(message), **fields)
                    log_event(log_path, "guardrail_blocked", level="WARNING", rule=rule, text=message, **fields)
                    response["reply"] = BLOCKED_REPLY
                elif reason:
                    log_event(log_path, "message_in", text=message, chars=len(message), **fields)
                    if model is None:
                        try:
                            model = get_model()
                        except RuntimeError:
                            pass
                    ticket = open_customer_ticket(
                        model, get_desk(), records, customer_id, reason, message,
                        thread_id=thread_id,
                    )
                    response["reply"] = "I’ve sent this to our support team."
                    if ticket["ok"]:
                        response["ticket"] = {"ticket_id": ticket["ticket_id"], "status": ticket["status"]}
                        log_event(log_path, "escalated", reason=reason, ticket_id=ticket["ticket_id"], **fields)
                    else:
                        response["reply"] = "Sorry, I couldn’t create a support ticket."
                else:
                    if agent is None:
                        model = model if model is not None else get_model()
                        store = store if store is not None else Store(db_path=db_path)
                        agent = build_customer_agent(model, store, get_desk(), search if search is not None else _ConfiguredSearch(),
                                                     records, log_path=log_path)
                    response = chat_once(agent, customer_id, request.chat_id, message)
                if response["reply"] == BLOCKED_REPLY:
                    blocks[thread_id] = blocks.get(thread_id, 0) + 1
                    if blocks[thread_id] == 3:
                        ticket = open_customer_ticket(
                            model, get_desk(), records, customer_id, "chat_flagged", "Chat blocked 3 times.",
                            thread_id=thread_id,
                        )
                        if ticket["ok"]:
                            response["ticket"] = {"ticket_id": ticket["ticket_id"], "status": ticket["status"]}
                            log_event(log_path, "chat_flagged", level="WARNING", ticket_id=ticket["ticket_id"], **fields)
            except Exception:
                log_event(log_path, "error", level="ERROR", where="customer_chat", error="Customer service failed", **fields)
                ticket = open_customer_ticket(
                    model, get_desk(), records, customer_id, "tool_error", "Customer service failed.",
                    thread_id=thread_id,
                )
                response["reply"] = "Sorry, QuickBasket couldn't complete that request."
                if ticket["ok"]:
                    response["ticket"] = {"ticket_id": ticket["ticket_id"], "status": ticket["status"]}
                    log_event(log_path, "escalated", reason="tool_error", ticket_id=ticket["ticket_id"], **fields)
            if ticket_data := response["ticket"]:
                response["reply"] += (f" Ticket {ticket_data['ticket_id']} ({ticket_data['status']})."
                                      " Our team replies within 24 hours.")
            response["reply"] = response["reply"].replace(token, "[REDACTED]")
            log_event(log_path, "message_out", text=response["reply"], **fields)
            return {"chat_id": request.chat_id, **response}

    return app


app = create_staff_app()
