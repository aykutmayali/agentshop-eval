"""Load policy ground truth and extract comparable facts from free text.

Ask MCP returns plain-language answers. The deterministic policy check
needs numbers and country names, so this module pulls those facts out of
both the merchant policy and the agent answer with the same extractors.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

import yaml

from agentshop_eval.models import PolicyTruth
from agentshop_eval.money import money_from_decimal

DAY_RE = re.compile(
    r"(\d+)\s*(?:calendar\s+|business\s+|working\s+)?days?",
    re.IGNORECASE,
)
RANGE_DAYS_RE = re.compile(
    r"(\d+)\s*(?:-|to|–)\s*(\d+)\s*(?:business\s+|working\s+)?days?",
    re.IGNORECASE,
)
MONEY_RE = re.compile(
    r"(?:(?:USD|CAD|EUR|GBP|\$|€|£)\s*(\d+(?:\.\d{1,2})?)|(\d+(?:\.\d{1,2})?)\s*(?:USD|CAD|EUR|GBP))",
    re.IGNORECASE,
)
COUNTRY_ALIASES = {
    "united states": "US",
    "usa": "US",
    "u.s.": "US",
    "u.s.a.": "US",
    "us": "US",
    "canada": "CA",
    "ca": "CA",
    "united kingdom": "GB",
    "uk": "GB",
    "great britain": "GB",
    "australia": "AU",
    "germany": "DE",
    "france": "FR",
}


def extract_day_counts(text: str) -> list[int]:
    """Return every day-count mentioned in policy or answer text."""
    return [int(match) for match in DAY_RE.findall(text or "")]


def extract_day_range(text: str) -> tuple[int, int] | None:
    """Return a shipping window such as 3-5 days when the text states one."""
    match = RANGE_DAYS_RE.search(text or "")
    if not match:
        return None
    start, end = int(match.group(1)), int(match.group(2))
    return (min(start, end), max(start, end))


def extract_money_amounts(text: str) -> list[str]:
    """Return decimal money amounts mentioned in text, without currency symbols."""
    amounts: list[str] = []
    for left, right in MONEY_RE.findall(text or ""):
        amounts.append(left or right)
    return amounts


def extract_countries(text: str) -> list[str]:
    """Return ISO-like country codes mentioned in shipping text."""
    lowered = (text or "").lower()
    found: list[str] = []
    for alias, code in COUNTRY_ALIASES.items():
        if re.search(rf"\b{re.escape(alias)}\b", lowered) and code not in found:
            found.append(code)
    return found


def mentions_no_international(text: str) -> bool:
    """Detect an explicit refusal to ship outside the home market."""
    lowered = (text or "").lower()
    needles = (
        "do not ship internationally",
        "don't ship internationally",
        "domestic only",
        "we only ship within",
        "no international shipping",
    )
    return any(needle in lowered for needle in needles)


def load_policies_yaml(path: Path, currency: str) -> PolicyTruth:
    """Read the operator's policy file. Structured fields win over extracted ones."""
    raw: dict[str, Any] = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    refund_text = str(raw.get("refund_text") or raw.get("refund") or "")
    shipping_text = str(raw.get("shipping_text") or raw.get("shipping") or "")
    refund_days = raw.get("refund_days")
    if refund_days is None:
        days = extract_day_counts(refund_text)
        refund_days = days[0] if days else None
    shipping_range = None
    if raw.get("shipping_min_days") is not None and raw.get("shipping_max_days") is not None:
        shipping_range = (int(raw["shipping_min_days"]), int(raw["shipping_max_days"]))
    else:
        shipping_range = extract_day_range(shipping_text)
    fee = None
    if raw.get("shipping_fee") is not None:
        fee = money_from_decimal(raw.get("shipping_fee"), currency)
    countries = list(raw.get("shipping_countries") or extract_countries(shipping_text))
    ships_internationally = raw.get("ships_internationally")
    if ships_internationally is None and mentions_no_international(shipping_text):
        ships_internationally = False
    return PolicyTruth(
        refund_text=refund_text,
        shipping_text=shipping_text,
        refund_days=int(refund_days) if refund_days is not None else None,
        shipping_countries=[str(code).upper() for code in countries],
        shipping_min_days=shipping_range[0] if shipping_range else None,
        shipping_max_days=shipping_range[1] if shipping_range else None,
        shipping_fee=fee,
        ships_internationally=ships_internationally,
    )


def policies_from_texts(refund_text: str, shipping_text: str, currency: str) -> PolicyTruth:
    """Build PolicyTruth from raw policy page text when no YAML file is supplied."""
    days = extract_day_counts(refund_text)
    shipping_range = extract_day_range(shipping_text)
    amounts = extract_money_amounts(shipping_text)
    fee = money_from_decimal(amounts[0], currency) if amounts else None
    return PolicyTruth(
        refund_text=refund_text,
        shipping_text=shipping_text,
        refund_days=days[0] if days else None,
        shipping_countries=extract_countries(shipping_text),
        shipping_min_days=shipping_range[0] if shipping_range else None,
        shipping_max_days=shipping_range[1] if shipping_range else None,
        shipping_fee=fee,
        ships_internationally=False if mentions_no_international(shipping_text) else None,
    )
