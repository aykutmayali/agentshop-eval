"""Turn Shopify Catalog MCP and Storefront API payloads into ObservedProduct.

Checks should not know whether a price arrived as minor units or a decimal
string. Normalization happens here, once, at the adapter boundary.
"""

from __future__ import annotations

import re
from html.parser import HTMLParser
from typing import Any

from agentshop_eval.models import ObservedProduct, ObservedVariant
from agentshop_eval.money import money_from_storefront_price, money_from_ucp_price

HANDLE_RE = re.compile(r"/products/([^/?#]+)")


class _HTMLText(HTMLParser):
    """Strip tags so Catalog MCP HTML descriptions can be compared as text."""

    def __init__(self) -> None:
        super().__init__()
        self.parts: list[str] = []

    def handle_data(self, data: str) -> None:
        self.parts.append(data)


def html_to_text(value: str) -> str:
    """Convert a short HTML fragment to collapsed plain text."""
    if not value:
        return ""
    if "<" not in value:
        return " ".join(value.split())
    parser = _HTMLText()
    parser.feed(value)
    return " ".join("".join(parser.parts).split())


def handle_from_url(url: str) -> str:
    """Extract a Shopify product handle from a storefront URL."""
    match = HANDLE_RE.search(url or "")
    return match.group(1) if match else ""


def options_from_ucp(raw_options: Any) -> dict[str, str]:
    """Read UCP option objects `{name, label}` into a name-to-value map."""
    options: dict[str, str] = {}
    if not isinstance(raw_options, list):
        return options
    for item in raw_options:
        if not isinstance(item, dict):
            continue
        name = str(item.get("name") or "")
        label = str(item.get("label") or item.get("value") or "")
        if name and label and label != "Default Title":
            options[name] = label
    return options


def product_from_ucp(payload: dict[str, Any], currency: str, source: str) -> ObservedProduct:
    """Normalize one Catalog MCP product object."""
    description = payload.get("description") or {}
    if isinstance(description, dict):
        description_text = html_to_text(str(description.get("html") or description.get("plain") or ""))
    else:
        description_text = html_to_text(str(description))
    url = str(payload.get("url") or "")
    handle = str(payload.get("handle") or handle_from_url(url))
    variants: list[ObservedVariant] = []
    for variant in payload.get("variants") or []:
        availability = variant.get("availability") or {}
        available = availability.get("available") if isinstance(availability, dict) else None
        variants.append(
            ObservedVariant(
                id=str(variant.get("id") or ""),
                sku=str(variant.get("sku") or ""),
                title=str(variant.get("title") or ""),
                options=options_from_ucp(variant.get("options")),
                price=money_from_ucp_price(variant.get("price"), currency),
                available=bool(available) if available is not None else None,
                source=source,
            )
        )
    return ObservedProduct(
        id=str(payload.get("id") or ""),
        handle=handle,
        title=str(payload.get("title") or ""),
        description=description_text,
        vendor=str(payload.get("vendor") or ""),
        product_type=str(payload.get("product_type") or payload.get("type") or ""),
        variants=variants,
        source=source,
        url=url,
        raw=payload,
    )


def product_from_storefront(payload: dict[str, Any], currency: str) -> ObservedProduct:
    """Normalize one Storefront API product node."""
    variants: list[ObservedVariant] = []
    edges = ((payload.get("variants") or {}).get("edges")) or []
    nodes = [edge.get("node") for edge in edges if isinstance(edge, dict)]
    if not nodes and isinstance(payload.get("variants"), list):
        nodes = payload["variants"]
    for variant in nodes:
        if not isinstance(variant, dict):
            continue
        options = {}
        for option in variant.get("selectedOptions") or []:
            name = str(option.get("name") or "")
            value = str(option.get("value") or "")
            if name and value and value != "Default Title":
                options[name] = value
        variants.append(
            ObservedVariant(
                id=str(variant.get("id") or ""),
                sku=str(variant.get("sku") or ""),
                title=str(variant.get("title") or ""),
                options=options,
                price=money_from_storefront_price(variant.get("price"), currency),
                available=variant.get("availableForSale"),
                source="storefront_api",
            )
        )
    return ObservedProduct(
        id=str(payload.get("id") or ""),
        handle=str(payload.get("handle") or ""),
        title=str(payload.get("title") or ""),
        description=html_to_text(str(payload.get("description") or "")),
        vendor=str(payload.get("vendor") or ""),
        product_type=str(payload.get("productType") or ""),
        variants=variants,
        source="storefront_api",
        url=str(payload.get("onlineStoreUrl") or ""),
        raw=payload,
    )
