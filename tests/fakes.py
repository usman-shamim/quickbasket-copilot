"""Scripted fake chat model for tests; never touches the network."""

from __future__ import annotations

from typing import Any

from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import AIMessage
from langchain_core.outputs import ChatGeneration, ChatResult
from langchain_core.runnables import RunnableLambda
from pydantic import Field


class FakeChatModel(BaseChatModel):
    """Return scripted replies, record messages and accept bind_tools."""

    responses: list[Any] = Field(default_factory=list)
    structured_responses: list[Any] = Field(default_factory=list)
    recorded_messages: list[Any] = Field(default_factory=list)
    recorded_tools: list[list[Any]] = Field(default_factory=list)
    response_index: int = 0
    structured_index: int = 0
    tool_call_counter: int = 0
    model_name: str = "fake-chat-model"

    @property
    def _llm_type(self) -> str:
        return "fake-chat-model"

    def bind_tools(self, tools, *, tool_choice=None, **kwargs):
        self.recorded_tools.append(list(tools))
        return self

    def _generate(self, messages, stop=None, run_manager=None, **kwargs):
        self.recorded_messages.append(list(messages))
        if self.response_index >= len(self.responses):
            raise RuntimeError("FakeChatModel: no scripted responses left")
        scripted = self.responses[self.response_index]
        self.response_index += 1
        if callable(scripted):
            scripted = scripted(messages)
        message = self._to_ai_message(scripted)
        return ChatResult(generations=[ChatGeneration(message=message)])

    def _to_ai_message(self, scripted: Any) -> AIMessage:
        if isinstance(scripted, AIMessage):
            return scripted
        if isinstance(scripted, str):
            return AIMessage(content=scripted)
        if isinstance(scripted, dict):
            tool_calls: list[Any] = []
            for index, raw_call in enumerate(scripted.get("tool_calls") or []):
                if not isinstance(raw_call, dict):
                    tool_calls.append(raw_call)
                    continue
                call_id = raw_call.get("id")
                if not call_id:
                    self.tool_call_counter += 1
                    call_id = f"call_{self.tool_call_counter}"
                tool_calls.append(
                    {
                        "name": raw_call.get("name") or raw_call.get("tool"),
                        "args": raw_call.get("args") or {},
                        "id": call_id,
                        "type": "tool_call",
                    }
                )
            return AIMessage(
                content=scripted.get("content", ""),
                tool_calls=tool_calls,
            )
        raise TypeError(f"Unsupported scripted response: {scripted!r}")

    def with_structured_output(self, schema, *, include_raw=False, **kwargs):
        def _invoke(prompt):
            self.recorded_messages.append(prompt)
            if self.structured_index >= len(self.structured_responses):
                raise RuntimeError(
                    "FakeChatModel: no scripted structured responses left"
                )
            item = self.structured_responses[self.structured_index]
            self.structured_index += 1
            if callable(item):
                item = item(prompt)
            if include_raw:
                return {
                    "raw": AIMessage(content=""),
                    "parsed": item,
                    "parsing_error": None,
                }
            return item

        return RunnableLambda(_invoke)
