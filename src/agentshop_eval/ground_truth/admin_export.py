"""Load a simple Admin-style JSON export when the merchant prefers JSON to CSV.

Shopify Admin GraphQL dumps vary by app. This loader accepts a documented
subset so the rest of the tool can stay format-agnostic. CSV remains the
primary path because every merchant can export it from Admin.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from agentshop_eval.models import ProductTruth, VariantTruth
from agentshop_eval.money import money_from_decimal


def load_admin_export(path: Path, currency: str) -> list[ProductTruth]:
    """Read `{ "products": [ ... ] }` JSON produced for this tool or a thin Admin dump."""
    payload = json.loads(path.read_text(encoding="utf-8"))
    products_raw = payload.get("products") if isinstance(payload, dict) else payload
    if not isinstance(products_raw, list):
        raise ValueError("Admin export must be a list of products or an object with a products list.")

    products: list[ProductTruth] = []
    for item in products_raw:
        variants: list[VariantTruth] = []
        for variant in item.get("variants") or []:
            options = _options_from_variant(variant)
            price = money_from_decimal(variant.get("price"), currency)
            if price is None:
                raise ValueError(f"Admin export variant is missing a price: {variant}")
            qty = variant.get("inventory_quantity", variant.get("inventoryQuantity"))
            qty_int = int(qty) if qty is not None and str(qty) != "" else None
            policy = str(variant.get("inventory_policy") or variant.get("inventoryPolicy") or "deny")
            tracked = bool(variant.get("inventory_tracked", True))
            available = (not tracked) or policy.lower() == "continue" or (qty_int or 0) > 0
            variants.append(
                VariantTruth(
                    sku=str(variant.get("sku") or ""),
                    title=str(variant.get("title") or "Default Title"),
                    options=options,
                    price=price,
                    compare_at=money_from_decimal(variant.get("compare_at_price"), currency),
                    inventory_qty=qty_int,
                    inventory_policy=policy,
                    inventory_tracked=tracked,
                    available=available,
                    variant_id=str(variant.get("id") or ""),
                )
            )
        products.append(
            ProductTruth(
                handle=str(item.get("handle") or ""),
                title=str(item.get("title") or ""),
                description=str(item.get("description") or item.get("body_html") or ""),
                vendor=str(item.get("vendor") or ""),
                product_type=str(item.get("product_type") or item.get("productType") or ""),
                tags=_tags(item.get("tags")),
                status=str(item.get("status") or "active"),
                published=bool(item.get("published", True)),
                variants=variants,
                product_id=str(item.get("id") or ""),
            )
        )
    return products


def _options_from_variant(variant: dict[str, Any]) -> dict[str, str]:
    if isinstance(variant.get("options"), dict):
        return {str(key): str(value) for key, value in variant["options"].items()}
    options: dict[str, str] = {}
    selected = variant.get("selectedOptions") or variant.get("selected_options") or []
    for option in selected:
        name = str(option.get("name") or "")
        value = str(option.get("value") or option.get("label") or "")
        if name and value and value != "Default Title":
            options[name] = value
    return options


def _tags(value: Any) -> list[str]:
    if isinstance(value, list):
        return [str(tag) for tag in value]
    if isinstance(value, str):
        return [tag.strip() for tag in value.split(",") if tag.strip()]
    return []
