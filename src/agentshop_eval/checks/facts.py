"""Compare product titles, vendors, types, and description facts.

Agents quote titles and attributes when they recommend a product. A drifted
title or a missing material claim is less urgent than a wrong price, but it
still produces wrong shopper answers.
"""

from __future__ import annotations

import re

from agentshop_eval.checks.matching import normalize_token
from agentshop_eval.models import Finding, GroundTruth, ObservedProduct

TAG_RE = re.compile(r"<[^>]+>")


def _plain(text: str) -> str:
    return normalize_token(TAG_RE.sub(" ", text or ""))


def check_facts(truth: GroundTruth, observed: dict[str, ObservedProduct]) -> list[Finding]:
    """Compare title, vendor, product type, and whether key description tokens survived."""
    findings: list[Finding] = []
    for product in truth.products:
        agent_product = observed.get(product.handle)
        if agent_product is None:
            findings.append(
                Finding(
                    check_id="facts.product_missing",
                    category="facts",
                    severity="medium",
                    status="fail",
                    subject=product.handle,
                    expected=product.title,
                    observed="Product was not returned by the agent surface.",
                    likely_cause="The product could not be resolved on the agent surface.",
                    fix="Confirm the product is published and searchable.",
                )
            )
            continue

        if normalize_token(agent_product.title) != normalize_token(product.title):
            findings.append(
                Finding(
                    check_id="facts.title_mismatch",
                    category="facts",
                    severity="medium",
                    status="fail",
                    subject=product.handle,
                    expected=product.title,
                    observed=agent_product.title,
                    likely_cause="The agent surface title differs from the merchant export.",
                    fix="Update the product title in Admin or investigate a channel-specific title override.",
                )
            )
        else:
            findings.append(
                Finding(
                    check_id="facts.title_match",
                    category="facts",
                    severity="info",
                    status="pass",
                    subject=product.handle,
                    expected=product.title,
                    observed=agent_product.title,
                    likely_cause="",
                    fix="",
                )
            )

        if product.vendor and agent_product.vendor:
            if normalize_token(product.vendor) != normalize_token(agent_product.vendor):
                findings.append(
                    Finding(
                        check_id="facts.vendor_mismatch",
                        category="facts",
                        severity="low",
                        status="fail",
                        subject=product.handle,
                        expected=product.vendor,
                        observed=agent_product.vendor,
                        likely_cause="Vendor on the agent surface does not match the export.",
                        fix="Check the product vendor in Admin.",
                    )
                )

        truth_description = _plain(product.description)
        observed_description = _plain(agent_product.description)
        if truth_description and observed_description:
            # Require that distinctive tokens from the merchant description still appear.
            tokens = [token for token in truth_description.split() if len(token) > 4][:8]
            missing = [token for token in tokens if token not in observed_description]
            if tokens and len(missing) >= max(1, (len(tokens) + 1) // 2):
                findings.append(
                    Finding(
                        check_id="facts.description_drift",
                        category="facts",
                        severity="medium",
                        status="fail",
                        subject=product.handle,
                        expected=product.description[:180],
                        observed=agent_product.description[:180],
                        likely_cause="The agent surface description is missing facts that the merchant export still contains.",
                        fix="Compare the Online Store description with the Catalog MCP product description. Republish if the channel copy is stale.",
                        evidence={"missing_tokens": missing},
                    )
                )
            else:
                findings.append(
                    Finding(
                        check_id="facts.description_match",
                        category="facts",
                        severity="info",
                        status="pass",
                        subject=product.handle,
                        expected="description tokens present",
                        observed="description tokens present",
                        likely_cause="",
                        fix="",
                    )
                )
        elif truth_description and not observed_description:
            findings.append(
                Finding(
                    check_id="facts.description_missing",
                    category="facts",
                    severity="low",
                    status="warn",
                    subject=product.handle,
                    expected=product.description[:180],
                    observed="(empty)",
                    likely_cause="The agent surface returned no description text.",
                    fix="Add a product description in Admin so agents have facts to quote.",
                )
            )
    return findings
