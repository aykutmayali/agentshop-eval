"""Compare size, color, and other option values between the export and the agent surface.

A shopper who asks for a blue medium needs the agent to see that exact
variant. Missing options or renamed values cause wrong-item recommendations.
"""

from __future__ import annotations

from agentshop_eval.checks.matching import match_variant, normalize_token, options_equal
from agentshop_eval.models import Finding, GroundTruth, ObservedProduct


def check_variants(truth: GroundTruth, observed: dict[str, ObservedProduct]) -> list[Finding]:
    """Check that every export variant and its options appear on the agent surface."""
    findings: list[Finding] = []
    for product in truth.products:
        agent_product = observed.get(product.handle)
        if agent_product is None:
            findings.append(
                Finding(
                    check_id="variants.product_missing",
                    category="variants",
                    severity="high",
                    status="fail",
                    subject=product.handle,
                    expected=f"{len(product.variants)} variants",
                    observed="Product was not returned by the agent surface.",
                    likely_cause="The product could not be resolved, so variant options could not be compared.",
                    fix="Make the product searchable on Storefront Catalog MCP, then re-run.",
                )
            )
            continue

        truth_option_names = {
            normalize_token(name) for variant in product.variants for name in variant.options
        }
        observed_option_names = {
            normalize_token(name)
            for variant in agent_product.variants
            for name in variant.options
        }
        missing_names = sorted(truth_option_names - observed_option_names)
        if missing_names:
            findings.append(
                Finding(
                    check_id="variants.option_name_missing",
                    category="variants",
                    severity="high",
                    status="fail",
                    subject=product.handle,
                    expected=", ".join(sorted(truth_option_names)),
                    observed=", ".join(sorted(observed_option_names)) or "(none)",
                    likely_cause="The agent surface dropped an option such as Size or Color.",
                    fix="Open the product in Admin and confirm option names. Then inspect Catalog MCP `get_product` options.",
                    evidence={"missing": missing_names},
                )
            )

        for variant in product.variants:
            match = match_variant(variant, agent_product.variants)
            subject = f"{product.handle} / {variant.sku or variant.title}"
            expected = ", ".join(f"{key}={value}" for key, value in variant.options.items()) or "Default Title"
            if match is None:
                findings.append(
                    Finding(
                        check_id="variants.missing",
                        category="variants",
                        severity="high",
                        status="fail",
                        subject=subject,
                        expected=expected,
                        observed="Variant not present on the agent surface.",
                        likely_cause="The variant is unpublished, filtered as unavailable, or identified by a different SKU.",
                        fix="Confirm the variant is active. If Catalog MCP hides unavailable items by default, re-query with the storefront extension filter `available: false` if your profile negotiates it.",
                    )
                )
                continue
            observed_label = ", ".join(f"{key}={value}" for key, value in match.options.items()) or match.title
            if variant.options and match.options and not options_equal(variant.options, match.options):
                findings.append(
                    Finding(
                        check_id="variants.option_mismatch",
                        category="variants",
                        severity="high",
                        status="fail",
                        subject=subject,
                        expected=expected,
                        observed=observed_label,
                        likely_cause="The agent surface returned a different size or color for this SKU.",
                        fix="Align option values in Admin with the Catalog MCP variant options. Watch for translated labels.",
                    )
                )
            else:
                findings.append(
                    Finding(
                        check_id="variants.match",
                        category="variants",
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
