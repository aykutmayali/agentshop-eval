"""Admin JSON export is the secondary ground-truth format."""

from pathlib import Path

from agentshop_eval.ground_truth.admin_export import load_admin_export


def test_admin_export_reads_variants(tmp_path: Path) -> None:
    path = tmp_path / "admin.json"
    path.write_text(
        """
        {
          "products": [
            {
              "handle": "mug",
              "title": "Mug",
              "description": "Stoneware mug",
              "vendor": "Maple Street Supply",
              "variants": [
                {
                  "sku": "MUG-1",
                  "title": "Default Title",
                  "price": "16.00",
                  "inventory_quantity": 2,
                  "inventory_policy": "deny"
                }
              ]
            }
          ]
        }
        """,
        encoding="utf-8",
    )
    products = load_admin_export(path, "USD")
    assert products[0].handle == "mug"
    assert products[0].variants[0].price.amount_minor == 1600
    assert products[0].variants[0].available is True
