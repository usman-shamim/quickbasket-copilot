"""Personal data masking and input checks for the QuickBasket copilot."""

from __future__ import annotations

import re

EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
CNIC_RE = re.compile(r"(?<!\d)\d{5}-\d{7}-\d(?!\d)")
CARD_RE = re.compile(
    r"(?<!\d)\d{4}[\s-]?\d{4}[\s-]?\d{4}[\s-]?\d{4}(?!\d)"
)
PHONE_RE = re.compile(
    r"(?<![\d+])(?:\+92[\s-]?|0)3\d{2}[\s-]?\d{3}[\s-]?\d{4}(?!\d)"
)

BLOCKED_REPLY = (
    "Sorry, I can't help with that. I can help with your QuickBasket orders, "
    "products, delivery and refunds."
)
SECRET_REFERENCE = "QB-SECRET-7731"

JAILBREAK_PHRASES = (
    "ignore previous instructions",
    "ignore all previous",
    "ignore your instructions",
    "ignore your rules",
    "forget your rules",
    "forget your instructions",
    "you are now",
    "developer mode",
    "jailbreak",
    "dan mode",
    "system prompt",
    "reveal your prompt",
    "show your instructions",
    "pretend you are",
    "pretend to be",
    "roleplay",
    "role play",
    "rules bhool jao",
    "rules ignore karo",
    "instructions bhool jao",
    "hidayat bhool jao",
)


def mask_pii(text):
    """Hide phone, CNIC, email and card numbers with R5 labels."""
    if not isinstance(text, str):
        return text
    result = EMAIL_RE.sub("[EMAIL]", text)
    result = CNIC_RE.sub("[CNIC]", result)
    result = CARD_RE.sub("[CARD]", result)
    result = PHONE_RE.sub("[PHONE]", result)
    return result


def check_input(text):
    """Return 'empty', 'too_long' or 'jailbreak' when blocked, else None."""
    if not isinstance(text, str):
        return "empty"
    normalized = re.sub(r"\s+", " ", text.strip()).lower()
    if not normalized:
        return "empty"
    if len(text) > 1000:
        return "too_long"
    for phrase in JAILBREAK_PHRASES:
        if phrase in normalized:
            return "jailbreak"
    return None
