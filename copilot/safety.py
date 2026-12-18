"""Personal data masking for the QuickBasket copilot."""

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


def mask_pii(text):
    """Hide phone, CNIC, email and card numbers with R5 labels."""
    if not isinstance(text, str):
        return text
    result = EMAIL_RE.sub("[EMAIL]", text)
    result = CNIC_RE.sub("[CNIC]", result)
    result = CARD_RE.sub("[CARD]", result)
    result = PHONE_RE.sub("[PHONE]", result)
    return result
