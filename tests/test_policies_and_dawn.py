"""Policy fact extraction and the Dawn hidden Sold out detector."""

from agentshop_eval.checks.dawn import check_dawn_sold_out
from agentshop_eval.checks.policies import check_policies
from agentshop_eval.ground_truth.policies import extract_day_counts, extract_day_range
from agentshop_eval.models import ObservedPolicyAnswer, PageObservation, PolicyTruth
from conftest import ground_truth, money, product, variant


def test_extractors() -> None:
    assert 30 in extract_day_counts("Returns within 30 days of delivery.")
    assert extract_day_range("Ships in 3-5 business days.") == (3, 5)


def test_refund_window_mismatch() -> None:
    policies = PolicyTruth(
        refund_text="Returns within 30 days.",
        shipping_text="We ship to the United States and Canada in 3-5 business days. Fee 8.00 USD.",
        refund_days=30,
        shipping_countries=["US", "CA"],
        shipping_min_days=3,
        shipping_max_days=5,
        shipping_fee=money("8.00"),
    )
    answers = [
        ObservedPolicyAnswer("What is your return policy?", "Returns within 14 days.", "ucp_mcp"),
        ObservedPolicyAnswer(
            "Where do you ship?",
            "We ship to the United States and Canada in 3-5 business days. Flat shipping fee is 8.00 USD.",
            "ucp_mcp",
        ),
    ]
    findings = check_policies(policies, answers)
    refund = next(finding for finding in findings if finding.check_id == "policies.refund_days_mismatch")
    assert refund.status == "fail"
    shipping = next(finding for finding in findings if finding.check_id == "policies.shipping_country_match")
    assert shipping.status == "pass"


DAWN_IN_STOCK_HTML = """
<div class="price price--large price--show-badge">
  <span class="badge price__badge-sold-out">Sold out</span>
</div>
"""

DAWN_SOLD_OUT_HTML = """
<div class="price price--large price--show-badge price--sold-out">
  <span class="badge price__badge-sold-out">Sold out</span>
</div>
"""


def test_hidden_dawn_badge_on_in_stock_product() -> None:
    truth = ground_truth(product("syrup", "Syrup", [variant("SYRUP", "18.00", available=True)]))
    pages = {"syrup": PageObservation("syrup", "http://example/products/syrup", DAWN_IN_STOCK_HTML)}
    findings = check_dawn_sold_out(truth, pages)
    assert findings[0].check_id == "dawn.hidden_sold_out"
    assert findings[0].status == "fail"
    assert "price.liquid" in findings[0].fix


def test_sold_out_badge_on_unavailable_product_passes() -> None:
    truth = ground_truth(product("candle", "Candle", [variant("CANDLE", "22.00", available=False, qty=0)]))
    pages = {"candle": PageObservation("candle", "http://example/products/candle", DAWN_SOLD_OUT_HTML)}
    findings = check_dawn_sold_out(truth, pages)
    assert findings[0].status == "pass"
