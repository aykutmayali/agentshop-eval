"""Command-line interface for AgentShop Eval.

Examples:
  agentshop-eval demo
  agentshop-eval run --config examples/offline.yaml
  agentshop-eval run --config store.yaml --i-own-or-have-consent
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from agentshop_eval import __version__
from agentshop_eval.config import ConfigError, load_config
from agentshop_eval.consent import ConsentError
from agentshop_eval.mock_server import MockStoreServer
from agentshop_eval.runner import run_evaluation


def build_parser() -> argparse.ArgumentParser:
    """Create the CLI parser."""
    parser = argparse.ArgumentParser(
        prog="agentshop-eval",
        description=(
            "Check whether a Shopify store's official agent surface matches "
            "the merchant's own product export and policies."
        ),
    )
    parser.add_argument("--version", action="version", version=f"agentshop-eval {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    run = sub.add_parser("run", help="Run an evaluation from a YAML config.")
    run.add_argument("--config", required=True, help="Path to a YAML config file.")
    run.add_argument(
        "--i-own-or-have-consent",
        action="store_true",
        help="Required for live requests. Confirms you own the store or have explicit consent.",
    )
    run.add_argument("--fail-under", type=float, default=None, help="Exit 2 if the overall score is below this value.")

    demo = sub.add_parser("demo", help="Run the offline fixture demo and write the sample report.")
    demo.add_argument(
        "--config",
        default=None,
        help="Optional config path. Defaults to examples/offline.yaml next to the repo root.",
    )

    mock = sub.add_parser("mock-server", help="Serve the fixture store until interrupted.")
    mock.add_argument("--host", default="127.0.0.1")
    mock.add_argument("--port", type=int, default=8765)
    return parser


def _default_demo_config() -> Path:
    here = Path(__file__).resolve()
    candidates = [
        Path.cwd() / "examples" / "offline.yaml",
        here.parents[2] / "examples" / "offline.yaml",
    ]
    for candidate in candidates:
        if candidate.is_file():
            return candidate
    raise FileNotFoundError("Could not find examples/offline.yaml. Pass --config.")


def main(argv: list[str] | None = None) -> int:
    """CLI entry point."""
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.command == "mock-server":
        server = MockStoreServer(args.host, args.port)
        url = server.start()
        print(f"Mock store listening at {url}")
        print("Press Ctrl+C to stop.")
        try:
            threading_wait()
        except KeyboardInterrupt:
            print("\nStopping mock store.")
        finally:
            server.stop()
        return 0

    try:
        config_path = Path(args.config) if getattr(args, "config", None) else _default_demo_config()
        if args.command == "demo" and not getattr(args, "config", None):
            config_path = _default_demo_config()
        config = load_config(config_path)
        report, paths = run_evaluation(
            config,
            cli_consent=bool(getattr(args, "i_own_or_have_consent", False)),
        )
    except (ConfigError, ConsentError, FileNotFoundError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1

    print(f"Store: {report.store_name}")
    print(f"Mode: {report.mode}")
    print(f"Overall score: {report.scorecard.overall}")
    for category in report.scorecard.categories:
        print(f"  {category.category}: {category.score}")
    print(f"HTML report: {paths['html']}")
    print(f"Markdown report: {paths['markdown']}")
    print(f"JSON report: {paths['json']}")

    fail_under = getattr(args, "fail_under", None)
    if fail_under is not None and report.scorecard.overall < fail_under:
        return 2
    return 0


def threading_wait() -> None:
    """Block the mock-server command until the process is interrupted."""
    import time

    while True:
        time.sleep(1)
