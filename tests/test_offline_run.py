"""The offline demo must run end to end against the mock store."""

from pathlib import Path

from agentshop_eval.cli import main
from agentshop_eval.config import load_config
from agentshop_eval.runner import run_evaluation

ROOT = Path(__file__).resolve().parents[1]


def test_offline_evaluation_writes_reports(tmp_path: Path) -> None:
    config = load_config(ROOT / "examples" / "offline.yaml")
    config.output.dir = tmp_path
    config.mock_port = 8766
    report, paths = run_evaluation(config)
    assert paths["html"].is_file()
    assert paths["markdown"].is_file()
    assert paths["json"].is_file()
    failed_ids = {finding.check_id for finding in report.findings if finding.status == "fail"}
    assert "price.mismatch" in failed_ids
    assert "availability.mismatch" in failed_ids
    assert "variants.missing" in failed_ids
    assert "policies.refund_days_mismatch" in failed_ids
    assert "dawn.hidden_sold_out" in failed_ids
    html = paths["html"].read_text(encoding="utf-8")
    assert "Independent tool, not affiliated with Shopify or OpenAI." in html
    assert report.scorecard.overall < 100


def test_live_cli_without_consent_exits_nonzero(tmp_path: Path) -> None:
    config_path = tmp_path / "live.yaml"
    config_path.write_text(
        """
mode: live
store:
  name: Example
  domain: example.myshopify.com
  base_url: https://example.myshopify.com
ground_truth:
  products_csv: products.csv
consent:
  i_own_or_have_consent: false
""",
        encoding="utf-8",
    )
    (tmp_path / "products.csv").write_text("URL handle,Title,Price\nmug,Mug,10.00\n", encoding="utf-8")
    assert main(["run", "--config", str(config_path)]) == 1


def test_demo_cli_succeeds() -> None:
    assert main(["demo"]) == 0
    report = ROOT / "examples" / "sample-report" / "report.html"
    assert report.is_file()
