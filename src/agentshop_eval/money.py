"""Price parsing helpers shared by CSV loading, adapters, and the price check.

The three Shopify surfaces this tool reads do not agree on price shape:
Catalog MCP uses integer minor units, the Storefront API uses decimal
strings, and a product CSV uses a plain decimal with no currency symbol.
"""

from __future__ import annotations

from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from typing import Any

from agentshop_eval.models import Money, currency_minor_digits


def decimal_to_minor(amount: Decimal, currency: str) -> int:
    """Convert a major-unit decimal (18.99) into minor units (1899)."""
    digits = currency_minor_digits(currency)
    scale = Decimal(10) ** digits
    quantized = (amount * scale).quantize(Decimal("1"), rounding=ROUND_HALF_UP)
    return int(quantized)


def parse_decimal_amount(value: Any) -> Decimal | None:
    """Parse a CSV or Storefront API price. Empty cells are treated as missing."""
    if value is None:
        return None
    text = str(value).strip().replace(",", "")
    if not text:
        return None
    try:
        return Decimal(text)
    except InvalidOperation:
        return None


def money_from_decimal(value: Any, currency: str) -> Money | None:
    """Build Money from a major-unit value such as a CSV `Price` cell."""
    amount = parse_decimal_amount(value)
    if amount is None:
        return None
    return Money(amount_minor=decimal_to_minor(amount, currency), currency=currency.upper())


def money_from_minor(amount: Any, currency: str) -> Money | None:
    """Build Money from a Catalog MCP minor-unit integer."""
    if amount is None or amount == "":
        return None
    try:
        minor = int(amount)
    except (TypeError, ValueError):
        return None
    return Money(amount_minor=minor, currency=str(currency or "").upper())


def money_from_ucp_price(payload: Any, fallback_currency: str) -> Money | None:
    """Read a UCP price object `{amount, currency}` from Catalog MCP."""
    if not isinstance(payload, dict):
        return None
    currency = str(payload.get("currency") or fallback_currency)
    return money_from_minor(payload.get("amount"), currency)


def money_from_storefront_price(payload: Any, fallback_currency: str) -> Money | None:
    """Read a Storefront API MoneyV2 object `{amount, currencyCode}`."""
    if not isinstance(payload, dict):
        return None
    currency = str(payload.get("currencyCode") or fallback_currency)
    return money_from_decimal(payload.get("amount"), currency)
