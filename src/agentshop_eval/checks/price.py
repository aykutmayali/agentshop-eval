"""Compare agent-visible prices to the merchant export.

A wrong price is a high-severity shopper harm: the agent can quote a number
the checkout will not honor. The check uses exact minor-unit equality.
"""

from __future__ import annotations

from agentshop_eval.checks.matching import match_variant
from agentshop_eval.models import Finding, GroundTruth, ObservedProduct


def check_prices(truth: GroundTruth, observed: dict[str, ObservedProduct]) -> list[Finding]:
    """Emit one finding per ground-truth variant."""
    findings: list[Finding] = []
    for product in truth.products:
        agent_product = observed.get(product.handle)
        if agent_product is None:
            findings.append(
                Finding(
                    check_id="price.product_missing",
                    category="price",
                    severity="high",
                    status="fail",
                    subject=product.handle,
                    expected=product.title,
                    observed="Product was not returned by the agent surface.",
                    likely_cause="The catalog search did not find this handle, or the product is unpublished on the agent channel.",
                    fix="Confirm the product is published to the Online Store and that Storefront Catalog MCP can search it by title or handle.",
                )
            )
            continue
        for variant in product.variants:
            match = match_variant(variant, agent_product.variants)
            subject = f"{product.handle} / {variant.sku or variant.title}"
            if match is None or match.price is None:
                findings.append(
                    Finding(
                        check_id="price.variant_missing",
                        category="price",
                        severity="high",
                        status="fail",
                        subject=subject,
                        expected=variant.price.format(),
                        observed="No matching agent variant with a price.",
                        likely_cause="The agent surface omitted this variant, or SKU and options did not line up with the export.",
                        fix="Check that the variant is published and that its SKU and option values match the product CSV.",
                    )
                )
                continue
            if match.price.currency != variant.price.currency:
                findings.append(
                    Finding(
                        check_id="price.currency_mismatch",
                        category="price",
                        severity="high",
                        status="fail",
                        subject=subject,
                        expected=variant.price.format(),
                        observed=match.price.format(),
                        likely_cause="The agent surface answered in a different presentment currency than the export.",
                        fix="Re-run with the store currency, or pass buyer country context that matches the export market.",
                    )
                )
                continue
            if match.price.amount_minor != variant.price.amount_minor:
                findings.append(
                    Finding(
                        check_id="price.mismatch",
                        category="price",
                        severity="high",
                        status="fail",
                        subject=subject,
                        expected=variant.price.format(),
                        observed=match.price.format(),
                        likely_cause="Catalog MCP or the Storefront API is serving a stale or market-specific price that differs from the merchant export.",
                        fix="Compare the variant price in Admin with the Catalog MCP `get_product` response. Republish the product if the channel price is stale.",
                        evidence={
                            "expected_minor": variant.price.amount_minor,
                            "observed_minor": match.price.amount_minor,
                            "source": match.source,
                        },
                    )
                )
            else:
                findings.append(
                    Finding(
                        check_id="price.match",
                        category="price",
                        severity="info",
                        status="pass",
                        subject=subject,
                        expected=variant.price.format(),
                        observed=match.price.format(),
                        likely_cause="",
                        fix="",
                    )
                )
    return findings
