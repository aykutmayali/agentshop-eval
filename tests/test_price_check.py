"""Price comparison is the core deterministic check."""

from agentshop_eval.checks.price import check_prices
from conftest import ground_truth, observed_product, observed_variant, product, variant


def test_matching_price_passes() -> None:
    truth = ground_truth(product("mug", "Mug", [variant("MUG-1", "16.00")]))
    observed = {"mug": observed_product("mug", "Mug", [observed_variant("MUG-1", 1600)])}
    findings = check_prices(truth, observed)
    assert findings[0].status == "pass"


def test_wrong_price_fails_with_fix() -> None:
    truth = ground_truth(product("mug", "Mug", [variant("MUG-1", "16.00")]))
    observed = {"mug": observed_product("mug", "Mug", [observed_variant("MUG-1", 1400)])}
    findings = check_prices(truth, observed)
    assert findings[0].status == "fail"
    assert findings[0].check_id == "price.mismatch"
    assert "16.00" in findings[0].expected
    assert "14.00" in findings[0].observed
    assert findings[0].fix


def test_missing_product_fails() -> None:
    truth = ground_truth(product("mug", "Mug", [variant("MUG-1", "16.00")]))
    findings = check_prices(truth, {})
    assert findings[0].check_id == "price.product_missing"
