"""Ticket triage: structured model output plus plain-Python rules."""

from __future__ import annotations

import re
from typing import Any, Literal

from pydantic import BaseModel

from copilot.store import normalize_order_id

TicketCategory = Literal[
    "order_status",
    "refund",
    "delivery_problem",
    "product_question",
    "complaint",
    "other",
]
TicketPriority = Literal["low", "normal", "high", "urgent"]
TicketLanguage = Literal["english", "urdu", "roman_urdu", "mixed"]


class TicketTriage(BaseModel):
    """Fixed triage shape returned for one customer message."""

    category: TicketCategory
    priority: TicketPriority
    language: TicketLanguage
    order_id: str | None = None
    summary: str
    needs_human: bool


SAFETY_WORDS = (
    "fire",
    "smoke",
    "spark",
    "sparks",
    "shock",
    "burn",
    "burnt",
    "poison",
    "poisoning",
    "vomit",
    "vomiting",
    "sick",
    "hospital",
    "aag",
    "dhuan",
    "dhuaan",
    "bimar",
    "bimaar",
    "ulti",
)

LEGAL_WORDS = (
    "lawyer",
    "wakeel",
    "court",
    "police",
    "legal",
    "viral",
    "social media",
    "facebook",
    "tiktok",
)


def _word_pattern(words: tuple[str, ...]) -> re.Pattern[str]:
    parts = [re.escape(word).replace(r"\ ", r"\s+") for word in words]
    return re.compile(
        r"(?<![A-Za-z0-9])(?:" + "|".join(parts) + r")(?![A-Za-z0-9])",
        re.IGNORECASE,
    )


_SAFETY_RE = _word_pattern(SAFETY_WORDS)
_LEGAL_RE = _word_pattern(LEGAL_WORDS)
_TEXT_ORDER_ID_RE = re.compile(
    r"(?<![A-Za-z0-9])#?\s*[Qq][Bb][\s-]?\d{4}(?![0-9A-Za-z])"
)


def _order_id_from_message(text: str) -> str | None:
    match = _TEXT_ORDER_ID_RE.search(text)
    if not match:
        return None
    return normalize_order_id(match.group(0).strip())


def apply_priority_rules(triage: TicketTriage, text: str) -> TicketTriage:
    """Apply R20 to R23 in plain Python and return a new TicketTriage."""
    message = text if isinstance(text, str) else ""
    normalized_order = normalize_order_id(triage.order_id) if triage.order_id else None
    if normalized_order is None:
        normalized_order = _order_id_from_message(message)
    priority: str = triage.priority
    needs_human = triage.needs_human
    if _SAFETY_RE.search(message):
        priority = "urgent"
        needs_human = True
    if _LEGAL_RE.search(message):
        if priority in {"low", "normal"}:
            priority = "high"
        needs_human = True
    summary = " ".join(triage.summary.split())[:120]
    return triage.model_copy(
        update={
            "order_id": normalized_order,
            "priority": priority,
            "needs_human": needs_human,
            "summary": summary,
        }
    )


def triage_message(text: str, model: Any) -> TicketTriage:
    """Classify one message: model structured output once, then Python rules."""
    structured = model.with_structured_output(TicketTriage)
    prompt = [
        {
            "role": "system",
            "content": (
                "Classify this QuickBasket customer support message. Fill "
                "TicketTriage with category, priority, language (english, urdu, "
                "roman_urdu or mixed), order_id in QB-1001 form or null, a one-line "
                "summary, and whether a human must handle it."
            ),
        },
        {"role": "user", "content": text},
    ]
    result = structured.invoke(prompt)
    if not isinstance(result, TicketTriage):
        result = TicketTriage.model_validate(result)
    return apply_priority_rules(result, text)
