"""Price conversion must stay exact across CSV, MCP, and Storefront shapes."""

from agentshop_eval.money import money_from_decimal, money_from_storefront_price, money_from_ucp_price


def test_csv_decimal_becomes_minor_units() -> None:
    price = money_from_decimal("18.00", "USD")
    assert price is not None
    assert price.amount_minor == 1800
    assert price.format() == "18.00 USD"


def test_ucp_minor_units_are_kept() -> None:
    price = money_from_ucp_price({"amount": 1899, "currency": "USD"}, "USD")
    assert price is not None
    assert price.amount_minor == 1899


def test_storefront_decimal_matches_csv() -> None:
    price = money_from_storefront_price({"amount": "16.0", "currencyCode": "USD"}, "USD")
    assert price is not None
    assert price.amount_minor == 1600


def test_jpy_has_zero_minor_digits() -> None:
    price = money_from_decimal("1200", "JPY")
    assert price is not None
    assert price.amount_minor == 1200
