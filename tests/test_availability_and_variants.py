"""Availability and variant option checks."""

from agentshop_eval.checks.availability import check_availability
from agentshop_eval.checks.variants import check_variants
from conftest import ground_truth, observed_product, observed_variant, product, variant


def test_sold_out_export_but_agent_says_available() -> None:
    truth = ground_truth(product("socks", "Socks", [variant("SOCK-M", "14.00", available=False, qty=0, options={"Size": "M"})]))
    observed = {
        "socks": observed_product(
            "socks",
            "Socks",
            [observed_variant("SOCK-M", 1400, available=True, options={"Size": "M"})],
        )
    }
    findings = check_availability(truth, observed)
    assert findings[0].status == "fail"
    assert findings[0].expected == "unavailable"
    assert findings[0].observed == "available"


def test_matching_availability_passes() -> None:
    truth = ground_truth(product("socks", "Socks", [variant("SOCK-M", "14.00", available=False, qty=0)]))
    observed = {"socks": observed_product("socks", "Socks", [observed_variant("SOCK-M", 1400, available=False)])}
    assert check_availability(truth, observed)[0].status == "pass"


def test_missing_color_variant_fails() -> None:
    truth = ground_truth(
        product(
            "tote",
            "Tote",
            [
                variant("TOTE-NAT", "28.00", options={"Color": "Natural"}),
                variant("TOTE-INK", "28.00", options={"Color": "Ink"}),
            ],
        )
    )
    observed = {
        "tote": observed_product(
            "tote",
            "Tote",
            [observed_variant("TOTE-NAT", 2800, options={"Color": "Natural"})],
        )
    }
    findings = check_variants(truth, observed)
    missing = [finding for finding in findings if finding.check_id == "variants.missing"]
    assert missing
    assert "TOTE-INK" in missing[0].subject


def test_size_and_color_match() -> None:
    truth = ground_truth(
        product("beanie", "Beanie", [variant("B-NAVY-M", "32.00", options={"Color": "Navy", "Size": "M"})])
    )
    observed = {
        "beanie": observed_product(
            "beanie",
            "Beanie",
            [observed_variant("B-NAVY-M", 3200, options={"Color": "Navy", "Size": "M"})],
        )
    }
    findings = [finding for finding in check_variants(truth, observed) if finding.check_id == "variants.match"]
    assert findings and findings[0].status == "pass"
