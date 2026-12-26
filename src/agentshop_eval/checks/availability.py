"""Compare agent-visible availability to merchant inventory.

Stock mistakes cause agents to recommend sold-out items or to hide items
that can still be bought. The CSV quantity is the merchant's own count.
"""

from __future__ import annotations

from agentshop_eval.checks.matching import match_variant
from agentshop_eval.models import Finding, GroundTruth, ObservedProduct


def check_availability(truth: GroundTruth, observed: dict[str, ObservedProduct]) -> list[Finding]:
    """Emit one availability finding per ground-truth variant."""
    findings: list[Finding] = []
    for product in truth.products:
        agent_product = observed.get(product.handle)
        if agent_product is None:
            findings.append(
                Finding(
                    check_id="availability.product_missing",
                    category="availability",
                    severity="high",
                    status="fail",
                    subject=product.handle,
                    expected="available" if product.any_available() else "unavailable",
                    observed="Product was not returned by the agent surface.",
                    likely_cause="The agent catalog did not return this product, so availability could not be checked.",
                    fix="Confirm the product is published and searchable on Storefront Catalog MCP.",
                )
            )
            continue
        for variant in product.variants:
            match = match_variant(variant, agent_product.variants)
            subject = f"{product.handle} / {variant.sku or variant.title}"
            expected = "available" if variant.available else "unavailable"
            if match is None or match.available is None:
                findings.append(
                    Finding(
                        check_id="availability.unknown",
                        category="availability",
                        severity="medium",
                        status="fail",
                        subject=subject,
                        expected=expected,
                        observed="Agent surface did not report availability for this variant.",
                        likely_cause="The matching variant was missing, or the payload omitted `availability.available`.",
                        fix="Inspect the Catalog MCP variant payload and the Storefront API `availableForSale` field.",
                    )
                )
                continue
            observed_label = "available" if match.available else "unavailable"
            if bool(match.available) != bool(variant.available):
                findings.append(
                    Finding(
                        check_id="availability.mismatch",
                        category="availability",
                        severity="high",
                        status="fail",
                        subject=subject,
                        expected=expected,
                        observed=observed_label,
                        likely_cause=(
                            "Inventory on the agent surface disagrees with the merchant export. "
                            "Common causes: a stale catalog cache, a multi-location quantity the CSV "
                            "did not include, or a continue-selling policy the agent ignored."
                        ),
                        fix=(
                            "Check Admin inventory for this SKU, including other locations. "
                            "If the CSV is single-location only, re-export inventory and re-run. "
                            "If Admin and the CSV agree, the agent surface is stale or wrong."
                        ),
                        evidence={
                            "inventory_qty": variant.inventory_qty,
                            "inventory_policy": variant.inventory_policy,
                            "source": match.source,
                        },
                    )
                )
            else:
                findings.append(
                    Finding(
                        check_id="availability.match",
                        category="availability",
                        severity="info",
                        status="pass",
                        subject=subject,
                        expected=expected,
                        observed=observed_label,
                        likely_cause="",
                        fix="",
                    )
                )
    return findings
