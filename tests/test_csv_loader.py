"""Shopify CSV exports use both modern and legacy column names."""

from pathlib import Path

from agentshop_eval.ground_truth.csv_loader import load_products_csv

FIXTURE = Path(__file__).resolve().parents[1] / "examples" / "fixture-store" / "products.csv"


def test_fixture_csv_groups_variants_and_reads_stock() -> None:
    products = load_products_csv(FIXTURE, "USD")
    by_handle = {product.handle: product for product in products}
    assert "wool-beanie" in by_handle
    beanie = by_handle["wool-beanie"]
    assert beanie.title == "Wool Beanie"
    assert len(beanie.variants) == 3
    navy_l = next(variant for variant in beanie.variants if variant.sku == "MSS-BEANIE-NAVY-L")
    assert navy_l.available is False
    assert navy_l.options == {"Color": "Navy", "Size": "L"}
    socks = by_handle["trail-socks"].variants[0]
    assert socks.available is False
    mug = by_handle["ceramic-mug"].variants[0]
    assert mug.price.amount_minor == 1600


def test_legacy_headers(tmp_path: Path) -> None:
    csv_path = tmp_path / "legacy.csv"
    csv_path.write_text(
        "Handle,Title,Variant SKU,Option1 Name,Option1 Value,Variant Price,Variant Inventory Qty,Variant Inventory Tracker\n"
        "hat,Wool Hat,HAT-1,Title,Default Title,20.00,2,shopify\n",
        encoding="utf-8",
    )
    products = load_products_csv(csv_path, "USD")
    assert products[0].handle == "hat"
    assert products[0].variants[0].price.amount_minor == 2000
    assert products[0].variants[0].available is True
