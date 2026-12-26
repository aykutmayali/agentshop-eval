"""Parse a Shopify product CSV export into ProductTruth records.

Shopify has shipped two header styles. Current Help Center docs use
`URL handle`, `Price`, and `Inventory quantity`. Older exports used
`Handle`, `Variant Price`, and `Variant Inventory Qty`. Both appear in
the wild, so the loader accepts either name.
"""

from __future__ import annotations

import csv
from pathlib import Path

from agentshop_eval.models import ProductTruth, VariantTruth
from agentshop_eval.money import money_from_decimal

# Each logical field lists accepted header spellings, newest first.
COLUMN_ALIASES: dict[str, tuple[str, ...]] = {
    "handle": ("URL handle", "Handle"),
    "title": ("Title",),
    "description": ("Description", "Body (HTML)"),
    "vendor": ("Vendor",),
    "product_type": ("Type", "Product Type"),
    "tags": ("Tags",),
    "published": ("Published on online store", "Published"),
    "status": ("Status",),
    "sku": ("SKU", "Variant SKU"),
    "option1_name": ("Option1 name", "Option1 Name"),
    "option1_value": ("Option1 value", "Option1 Value"),
    "option2_name": ("Option2 name", "Option2 Name"),
    "option2_value": ("Option2 value", "Option2 Value"),
    "option3_name": ("Option3 name", "Option3 Name"),
    "option3_value": ("Option3 value", "Option3 Value"),
    "price": ("Price", "Variant Price"),
    "compare_at": ("Compare-at price", "Variant Compare At Price"),
    "inventory_qty": ("Inventory quantity", "Variant Inventory Qty"),
    "inventory_policy": ("Continue selling when out of stock", "Variant Inventory Policy"),
    "inventory_tracker": ("Inventory tracker", "Variant Inventory Tracker"),
    "variant_id": ("Variant ID",),
    "product_id": ("Product ID", "ID"),
}


def _header_map(fieldnames: list[str]) -> dict[str, str]:
    """Map logical field names onto the actual CSV headers present in the file."""
    present = {name.strip(): name for name in fieldnames if name}
    resolved: dict[str, str] = {}
    for logical, aliases in COLUMN_ALIASES.items():
        for alias in aliases:
            if alias in present:
                resolved[logical] = present[alias]
                break
            # Shopify headers are sometimes exported with different spacing.
            for header in present:
                if header.lower() == alias.lower():
                    resolved[logical] = present[header]
                    break
            if logical in resolved:
                break
    return resolved


def _cell(row: dict[str, str], headers: dict[str, str], logical: str) -> str:
    header = headers.get(logical)
    if not header:
        return ""
    return (row.get(header) or "").strip()


def _truthy(value: str, default: bool = True) -> bool:
    if not value:
        return default
    return value.strip().lower() in {"true", "yes", "1", "active"}


def _inventory_available(qty_text: str, policy: str, tracker: str) -> tuple[int | None, bool, bool]:
    """Decide whether a CSV variant can be sold.

    Untracked inventory is treated as available: Shopify still sells those
    variants. Tracked inventory is available when quantity is positive or
    the merchant continues selling when out of stock.
    """
    tracked = tracker.lower() == "shopify" if tracker else bool(qty_text)
    qty: int | None
    try:
        qty = int(qty_text) if qty_text else None
    except ValueError:
        qty = None
    policy_norm = policy.strip().lower()
    continues = policy_norm in {"continue", "true", "yes", "1"}
    if not tracked:
        return qty, False, True
    if continues:
        return qty, True, True
    if qty is None:
        return qty, True, True
    return qty, True, qty > 0


def _variant_title(options: dict[str, str]) -> str:
    if not options:
        return "Default Title"
    if list(options.values()) == ["Default Title"]:
        return "Default Title"
    return " / ".join(options.values())


def load_products_csv(path: Path, currency: str) -> list[ProductTruth]:
    """Read a Shopify product CSV and group variant rows by handle."""
    with path.open(encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        if not reader.fieldnames:
            raise ValueError(f"Product CSV has no header row: {path}")
        headers = _header_map(list(reader.fieldnames))
        if "handle" not in headers:
            raise ValueError(
                "Product CSV must include a URL handle or Handle column. "
                f"Found: {reader.fieldnames}"
            )

        products: dict[str, ProductTruth] = {}
        option_names: dict[str, dict[str, str]] = {}

        for row in reader:
            product_handle = _cell(row, headers, "handle")
            if not product_handle:
                continue

            if product_handle not in products:
                tags = [tag.strip() for tag in _cell(row, headers, "tags").split(",") if tag.strip()]
                products[product_handle] = ProductTruth(
                    handle=product_handle,
                    title=_cell(row, headers, "title"),
                    description=_cell(row, headers, "description"),
                    vendor=_cell(row, headers, "vendor"),
                    product_type=_cell(row, headers, "product_type"),
                    tags=tags,
                    status=_cell(row, headers, "status") or "active",
                    published=_truthy(_cell(row, headers, "published"), default=True),
                    variants=[],
                    product_id=_cell(row, headers, "product_id"),
                )
                option_names[product_handle] = {}

            # Option names live on the first row of a product; later rows inherit them.
            for index in (1, 2, 3):
                name = _cell(row, headers, f"option{index}_name")
                if name:
                    option_names[product_handle][f"option{index}"] = name

            options: dict[str, str] = {}
            for index in (1, 2, 3):
                value = _cell(row, headers, f"option{index}_value")
                name = option_names[product_handle].get(f"option{index}", "")
                if name and value and not (name == "Title" and value == "Default Title"):
                    options[name] = value
                elif name == "Title" and value == "Default Title":
                    options = {}

            price = money_from_decimal(_cell(row, headers, "price"), currency)
            if price is None:
                raise ValueError(f"Missing price for {product_handle} in {path}")
            compare_at = money_from_decimal(_cell(row, headers, "compare_at"), currency)
            qty, tracked, available = _inventory_available(
                _cell(row, headers, "inventory_qty"),
                _cell(row, headers, "inventory_policy"),
                _cell(row, headers, "inventory_tracker"),
            )
            products[product_handle].variants.append(
                VariantTruth(
                    sku=_cell(row, headers, "sku"),
                    title=_variant_title(options),
                    options=options,
                    price=price,
                    compare_at=compare_at,
                    inventory_qty=qty,
                    inventory_policy=_cell(row, headers, "inventory_policy") or "deny",
                    inventory_tracked=tracked,
                    available=available,
                    variant_id=_cell(row, headers, "variant_id"),
                )
            )

    return list(products.values())
