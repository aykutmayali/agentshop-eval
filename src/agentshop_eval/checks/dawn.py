"""Detect Dawn's hidden Sold out badge in raw product HTML.

Dawn's `snippets/price.liquid` always prints
`<span class="badge price__badge-sold-out">Sold out</span>` when badges are
shown. CSS hides that badge unless the price wrapper also has
`price--sold-out`. Shoppers do not see the hidden text. Systems that read
raw HTML, including some AI crawlers, can.

This check flags an in-stock product whose HTML still contains that badge
while the wrapper is not marked sold out.
"""

from __future__ import annotations

import re

from agentshop_eval.models import Finding, GroundTruth, PageObservation

BADGE_RE = re.compile(
    r'class="[^"]*price__badge-sold-out[^"]*"[^>]*>\s*([^<]+)\s*<',
    re.IGNORECASE,
)
PRICE_WRAPPER_RE = re.compile(
    r'<div[^>]*class="([^"]*\bprice\b[^"]*)"',
    re.IGNORECASE,
)
SOLD_OUT_TEXT_RE = re.compile(r"\bsold out\b", re.IGNORECASE)


def check_dawn_sold_out(
    truth: GroundTruth,
    pages: dict[str, PageObservation],
) -> list[Finding]:
    """Flag in-stock products whose raw HTML still says Sold out."""
    findings: list[Finding] = []
    for product in truth.products:
        page = pages.get(product.handle)
        if page is None or not page.html:
            findings.append(
                Finding(
                    check_id="dawn.page_missing",
                    category="theme_html",
                    severity="low",
                    status="skip",
                    subject=product.handle,
                    expected="product HTML",
                    observed="Product page was not fetched.",
                    likely_cause="Page fetching was disabled or the product URL returned no HTML.",
                    fix="Enable surfaces.fetch_product_pages and confirm /products/{handle} is public.",
                )
            )
            continue

        in_stock = product.any_available()
        badges = [text.strip() for text in BADGE_RE.findall(page.html)]
        wrappers = PRICE_WRAPPER_RE.findall(page.html)
        wrapper_sold_out = any("price--sold-out" in wrapper.split() or "price--sold-out" in wrapper for wrapper in wrappers)
        raw_mentions = bool(SOLD_OUT_TEXT_RE.search(page.html))
        has_dawn_badge = bool(badges)

        if in_stock and has_dawn_badge and not wrapper_sold_out:
            findings.append(
                Finding(
                    check_id="dawn.hidden_sold_out",
                    category="theme_html",
                    severity="high",
                    status="fail",
                    subject=product.handle,
                    expected="In-stock product HTML should not advertise Sold out.",
                    observed=f"Hidden Dawn badge text: {badges[0]!r}; price wrapper sold-out class: {wrapper_sold_out}",
                    likely_cause=(
                        "Dawn and Dawn-based themes print the Sold out badge in HTML on every "
                        "product page and hide it with CSS unless the product is unavailable."
                    ),
                    fix=(
                        "In snippets/price.liquid, render the sold-out badge only when the product "
                        "or selected variant is actually unavailable. Re-test variant switching after the change."
                    ),
                    evidence={"url": page.url, "badges": badges, "wrappers": wrappers[:3]},
                )
            )
        elif in_stock and raw_mentions and not wrapper_sold_out:
            findings.append(
                Finding(
                    check_id="dawn.sold_out_text_in_stock",
                    category="theme_html",
                    severity="medium",
                    status="warn",
                    subject=product.handle,
                    expected="In-stock product HTML should not say Sold out.",
                    observed="Raw HTML contains the words 'sold out' while the product is in stock.",
                    likely_cause="Theme or app markup includes sold-out copy that shoppers may not see.",
                    fix="Search the product page source for 'sold out' and remove or gate any hidden labels.",
                    evidence={"url": page.url},
                )
            )
        elif (not in_stock) and (has_dawn_badge or wrapper_sold_out or raw_mentions):
            findings.append(
                Finding(
                    check_id="dawn.sold_out_correct",
                    category="theme_html",
                    severity="info",
                    status="pass",
                    subject=product.handle,
                    expected="Sold-out product may say Sold out.",
                    observed="Sold-out markup is present and the export says the product is unavailable.",
                    likely_cause="",
                    fix="",
                )
            )
        else:
            findings.append(
                Finding(
                    check_id="dawn.no_hidden_sold_out",
                    category="theme_html",
                    severity="info",
                    status="pass",
                    subject=product.handle,
                    expected="No hidden Sold out badge on an in-stock product.",
                    observed="No conflicting Sold out markup found.",
                    likely_cause="",
                    fix="",
                )
            )
    return findings
