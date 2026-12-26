"""Shared fixtures for comparison tests. These builders avoid HTTP."""

from __future__ import annotations

from agentshop_eval.models import (
    GroundTruth,
    Money,
    ObservedProduct,
    ObservedVariant,
    PolicyTruth,
    ProductTruth,
    VariantTruth,
)


def money(amount: str, currency: str = "USD") -> Money:
    from agentshop_eval.money import money_from_decimal

    parsed = money_from_decimal(amount, currency)
    assert parsed is not None
    return parsed


def variant(
    sku: str,
    price: str,
    *,
    available: bool = True,
    options: dict[str, str] | None = None,
    qty: int = 3,
) -> VariantTruth:
    options = options or {}
    return VariantTruth(
        sku=sku,
        title=" / ".join(options.values()) if options else "Default Title",
        options=options,
        price=money(price),
        compare_at=None,
        inventory_qty=qty,
        inventory_policy="deny",
        inventory_tracked=True,
        available=available,
    )


def product(handle: str, title: str, variants: list[VariantTruth], description: str = "A useful product description.") -> ProductTruth:
    return ProductTruth(
        handle=handle,
        title=title,
        description=description,
        vendor="Maple Street Supply",
        product_type="Fixture",
        tags=[],
        status="active",
        published=True,
        variants=variants,
    )


def observed_variant(
    sku: str,
    price_minor: int,
    *,
    available: bool = True,
    options: dict[str, str] | None = None,
) -> ObservedVariant:
    options = options or {}
    return ObservedVariant(
        id=f"gid://shopify/ProductVariant/{sku}",
        sku=sku,
        title=" / ".join(options.values()) if options else "Default Title",
        options=options,
        price=Money(price_minor, "USD"),
        available=available,
        source="ucp_mcp",
    )


def observed_product(handle: str, title: str, variants: list[ObservedVariant], description: str = "A useful product description.") -> ObservedProduct:
    return ObservedProduct(
        id=f"gid://shopify/Product/{handle}",
        handle=handle,
        title=title,
        description=description,
        vendor="Maple Street Supply",
        product_type="Fixture",
        variants=variants,
        source="ucp_mcp",
    )


def ground_truth(*products: ProductTruth, policies: PolicyTruth | None = None) -> GroundTruth:
    return GroundTruth(
        store_name="Maple Street Supply",
        currency="USD",
        products=list(products),
        policies=policies
        or PolicyTruth(
            refund_text="Returns within 30 days of delivery.",
            shipping_text="We ship to the United States and Canada in 3-5 business days. Flat shipping fee is 8.00 USD.",
            refund_days=30,
            shipping_countries=["US", "CA"],
            shipping_min_days=3,
            shipping_max_days=5,
            shipping_fee=money("8.00"),
            ships_internationally=True,
        ),
        source="test",
    )
