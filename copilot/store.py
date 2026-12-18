"""Store rules for orders, products, refunds and tickets."""

from __future__ import annotations

import json
import re
from datetime import date
from pathlib import Path
from threading import RLock
from typing import Any

from copilot.config import store_today
from copilot.safety import mask_pii

_ORDER_ID_RE = re.compile(r"^[Qq][Bb][ -]?(\d{4})$")

TICKET_CATEGORIES = {
    "order_status",
    "refund",
    "delivery_problem",
    "product_question",
    "complaint",
    "other",
}
TICKET_PRIORITIES = {"low", "normal", "high", "urgent"}
REFUND_REASONS = {
    "damaged",
    "wrong_item",
    "missing",
    "expired",
    "not_working",
    "changed_mind",
}
CATEGORY_REASONS = {
    "fresh": {"damaged", "wrong_item", "missing", "expired"},
    "grocery": {"damaged", "wrong_item", "missing", "expired", "changed_mind"},
    "household": {"damaged", "wrong_item", "missing", "changed_mind"},
    "electronics": {"damaged", "wrong_item", "missing", "not_working"},
}


def normalize_order_id(text: Any) -> str | None:
    """Turn an order ID typed in any accepted form into 'QB-1001', or None."""
    if not isinstance(text, str):
        return None
    cleaned = text.strip()
    if cleaned.startswith("#"):
        cleaned = cleaned[1:].strip()
    match = _ORDER_ID_RE.match(cleaned)
    if not match:
        return None
    return f"QB-{match.group(1)}"


def _mask_display_phone(phone: Any) -> str:
    digits = re.sub(r"\D", "", str(phone))
    if len(digits) < 6:
        return "*" * len(digits)
    return f"{digits[:4]}-{'*' * (len(digits) - 6)}{digits[-2:]}"


def _normalize_reason(reason: Any) -> str:
    if not isinstance(reason, str):
        return ""
    return re.sub(r"[\s-]+", "_", reason.strip().lower())


class Store:
    """In-memory store with orders, products and its own tickets and refunds."""

    def __init__(self, data_dir: str | Path = "data", today: str | None = None):
        self.data_dir = Path(data_dir)
        self.today = today if today else store_today()
        orders_path = self.data_dir / "orders.json"
        products_path = self.data_dir / "products.json"
        with orders_path.open(encoding="utf-8") as handle:
            self._orders = json.load(handle)
        with products_path.open(encoding="utf-8") as handle:
            self._products = json.load(handle)
        self._orders_by_id = {order["order_id"].upper(): order for order in self._orders}
        self._products_by_sku = {
            product["sku"].upper(): product for product in self._products
        }
        self._tickets: list[dict[str, Any]] = []
        self._refunds: list[dict[str, Any]] = []
        self._next_ticket = 1
        self._next_refund = 1
        self._refund_lock = RLock()

    def _find_order(self, order_id: Any) -> dict[str, Any] | None:
        normalized = normalize_order_id(order_id)
        if normalized is None:
            return None
        return self._orders_by_id.get(normalized.upper())

    @staticmethod
    def _find_item(order: dict[str, Any], sku: Any) -> dict[str, Any] | None:
        if not isinstance(sku, str):
            return None
        wanted = sku.strip().upper()
        for item in order.get("items", []):
            if item["sku"].upper() == wanted:
                return item
        return None

    def get_order(self, order_id: Any) -> dict[str, Any] | None:
        """Return a safe order dict for the model, or None when not found."""
        order = self._find_order(order_id)
        if order is None:
            return None
        items = []
        for item in order.get("items", []):
            product = self._products_by_sku.get(item["sku"].upper(), {})
            items.append(
                {
                    "sku": item["sku"],
                    "name": product.get("name", ""),
                    "category": product.get("category", ""),
                    "qty": item["qty"],
                    "price": item["price"],
                    "line_total": item["qty"] * item["price"],
                }
            )
        return {
            "order_id": order["order_id"],
            "customer_name": order["customer_name"],
            "phone": _mask_display_phone(order["phone"]),
            "area": order["area"],
            "note": mask_pii(order.get("note") or ""),
            "status": order["status"],
            "placed_on": order["placed_on"],
            "delivered_on": order.get("delivered_on"),
            "items": items,
            "delivery_fee": order["delivery_fee"],
            "total": order["total"],
        }

    def find_products(self, query: Any) -> list[dict[str, Any]]:
        """Find at most 5 products by part of name or SKU, case-insensitive."""
        if not isinstance(query, str):
            return []
        needle = query.strip().lower()
        if not needle:
            return []
        results = []
        for product in self._products:
            if needle in product["name"].lower() or needle in product["sku"].lower():
                results.append(
                    {
                        "sku": product["sku"],
                        "name": product["name"],
                        "category": product["category"],
                        "price": product["price"],
                        "in_stock": product["in_stock"],
                    }
                )
                if len(results) == 5:
                    break
        return results

    def check_refund(self, order_id: Any, sku: Any, reason: Any) -> dict[str, Any]:
        """Check all refund rules; amount is 0 when not eligible."""
        with self._refund_lock:
            return self._check_refund(order_id, sku, reason)

    def _check_refund(
        self, order_id: Any, sku: Any, reason: Any
    ) -> dict[str, Any]:
        """Check refund rules while the caller holds the refund lock."""
        def refuse(message: str) -> dict[str, Any]:
            return {"eligible": False, "amount": 0, "message": message}

        order = self._find_order(order_id)
        if order is None:
            return refuse("Order not found.")
        if order.get("status") != "delivered":
            return refuse("Only delivered orders can get a refund.")
        item = self._find_item(order, sku)
        if item is None:
            return refuse("This item is not in that order.")
        normalized_reason = _normalize_reason(reason)
        if normalized_reason not in REFUND_REASONS:
            return refuse("This refund reason is not accepted.")
        product = self._products_by_sku.get(item["sku"].upper(), {})
        category = product.get("category", "")
        if normalized_reason not in CATEGORY_REASONS.get(category, set()):
            return refuse(
                f"The reason {normalized_reason} is not allowed for {category} items."
            )
        delivered_on = order.get("delivered_on")
        if not delivered_on:
            return refuse("This order has no delivery date.")
        try:
            delivered = date.fromisoformat(str(delivered_on))
            today = date.fromisoformat(str(self.today))
        except ValueError:
            return refuse("The order date cannot be checked.")
        days = (today - delivered).days
        if days < 0:
            return refuse("This order is not delivered yet.")
        limit = 1 if category == "fresh" else 7
        if days > limit:
            return refuse("This item is past the refund time limit.")
        for refund in self._refunds:
            same_order = refund["order_id"].upper() == order["order_id"].upper()
            same_sku = refund["sku"].upper() == item["sku"].upper()
            if same_order and same_sku:
                return refuse("This item line was already refunded.")
        amount = item["qty"] * item["price"]
        return {
            "eligible": True,
            "amount": amount,
            "message": f"Eligible for a refund of Rs {amount}.",
        }

    def issue_refund(self, order_id: Any, sku: Any, reason: Any) -> dict[str, Any]:
        """Issue a refund after checking every rule again in code."""
        with self._refund_lock:
            check = self.check_refund(order_id, sku, reason)
            if not check["eligible"]:
                return {"ok": False, "error": check["message"]}
            order = self._find_order(order_id)
            item = self._find_item(order, sku)
            refund_id = f"RF-{self._next_refund:04d}"
            self._next_refund += 1
            self._refunds.append(
                {
                    "refund_id": refund_id,
                    "order_id": order["order_id"],
                    "sku": item["sku"],
                    "reason": _normalize_reason(reason),
                    "amount": check["amount"],
                }
            )
            return {"ok": True, "refund_id": refund_id, "amount": check["amount"]}

    def create_ticket(
        self,
        summary: Any,
        category: Any,
        priority: Any,
        order_id: Any = None,
    ) -> dict[str, Any]:
        """Create a ticket after checking summary, category, priority and order."""
        if not isinstance(summary, str) or not summary.strip() or len(summary) > 200:
            return {"ok": False, "error": "Summary must be 1 to 200 characters."}
        if category not in TICKET_CATEGORIES:
            return {"ok": False, "error": "Unknown ticket category."}
        if priority not in TICKET_PRIORITIES:
            return {"ok": False, "error": "Unknown ticket priority."}
        normalized_order = None
        if order_id not in (None, ""):
            normalized_order = normalize_order_id(order_id)
            if normalized_order is None or self._find_order(normalized_order) is None:
                return {"ok": False, "error": "Order not found."}
        ticket_id = f"T-{self._next_ticket:04d}"
        self._next_ticket += 1
        self._tickets.append(
            {
                "ticket_id": ticket_id,
                "summary": mask_pii(summary),
                "category": category,
                "priority": priority,
                "order_id": normalized_order,
            }
        )
        return {"ok": True, "ticket_id": ticket_id}

    def list_tickets(self) -> list[dict[str, Any]]:
        """Return a copy of this store's tickets."""
        return [dict(ticket) for ticket in self._tickets]

    def list_refunds(self) -> list[dict[str, Any]]:
        """Return a copy of this store's refunds."""
        with self._refund_lock:
            return [dict(refund) for refund in self._refunds]
