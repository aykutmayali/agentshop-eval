"""Orchestrate one evaluation: consent, ground truth, adapters, checks, reports.

The runner is the only place that decides which surfaces to call. Checks
never open network connections, which keeps comparison tests offline.
"""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

from agentshop_eval import __version__
from agentshop_eval.adapters.legacy_mcp import LegacyStorefrontMcpAdapter
from agentshop_eval.adapters.public_pages import PublicPagesAdapter
from agentshop_eval.adapters.storefront_api import StorefrontApiAdapter
from agentshop_eval.adapters.ucp_mcp import UcpMcpAdapter
from agentshop_eval.checks.registry import run_checks
from agentshop_eval.config import AppConfig
from agentshop_eval.consent import require_consent
from agentshop_eval.ground_truth.loader import load_ground_truth, merge_fetched_policies
from agentshop_eval.http import HttpClient
from agentshop_eval.judge.openai_compat import OpenAICompatibleJudge
from agentshop_eval.models import Finding, ObservedPolicyAnswer, ObservedProduct, PageObservation, Report
from agentshop_eval.mock_server import MockStoreServer
from agentshop_eval.report import write_reports
from agentshop_eval.scoring import score_findings

REFUND_QUESTION = "What is your return and refund policy?"
SHIPPING_QUESTION = "Where do you ship, how long does shipping take, and what does it cost?"


def run_evaluation(config: AppConfig, *, cli_consent: bool = False) -> tuple[Report, dict[str, Path]]:
    """Run the full pipeline and write reports. Returns the report and output paths."""
    require_consent(mode=config.mode, cli_flag=cli_consent, config_flag=config.consent)
    started = datetime.now(timezone.utc).isoformat()
    notes: list[str] = [
        "This tool does not query the ChatGPT, Gemini, Copilot, or other consumer AI apps.",
        "Independent tool, not affiliated with Shopify or OpenAI.",
    ]
    mock: MockStoreServer | None = None
    if config.mode == "offline" and config.use_mock_server:
        mock = MockStoreServer(config.mock_host, config.mock_port)
        try:
            mock.start()
        except OSError:
            # Port already taken: assume a mock server is already running.
            mock = None
        config.store.base_url = f"http://{config.mock_host}:{config.mock_port}"
        notes.append(f"Offline mode used the local mock store at {config.store.base_url}.")

    http = HttpClient(pause_seconds=config.surfaces.request_pause_seconds)
    surfaces: list[str] = []
    try:
        truth = load_ground_truth(config)
        observed: dict[str, ObservedProduct] = {}
        policy_answers: list[ObservedPolicyAnswer] = []
        pages: dict[str, PageObservation] = {}

        if config.surfaces.ucp_mcp:
            ucp = UcpMcpAdapter(
                http,
                config.store.base_url,
                currency=config.store.currency,
                catalog_profile=config.surfaces.catalog_profile,
                ask_profile=config.surfaces.ask_profile,
            )
            surfaces.append("ucp_mcp")
            try:
                profile = ucp.discover_profile()
                notes.append(f"Read UCP profile version {(profile.get('ucp') or {}).get('version', 'unknown')}.")
            except Exception as exc:  # noqa: BLE001
                notes.append(f"UCP profile could not be read: {exc}")
            try:
                tools = ucp.list_tools()
                notes.append("UCP MCP tools: " + (", ".join(tools) if tools else "(none listed)"))
            except Exception as exc:  # noqa: BLE001
                notes.append(f"tools/list failed: {exc}")
            for product in truth.products:
                try:
                    found = ucp.get_product(product.handle, product.product_id)
                except Exception as exc:  # noqa: BLE001
                    notes.append(f"get_product failed for {product.handle}: {exc}")
                    found = None
                if found:
                    observed[product.handle] = found
            if config.checks.policies:
                for question in (REFUND_QUESTION, SHIPPING_QUESTION):
                    answer = ucp.ask_policy(question)
                    if answer:
                        policy_answers.append(answer)

        storefront: StorefrontApiAdapter | None = None
        if config.surfaces.storefront_api:
            domain = config.store.base_url if config.mode == "offline" else config.store.domain
            storefront = StorefrontApiAdapter(
                http,
                domain,
                currency=config.store.currency,
                api_version=config.surfaces.storefront_api_version,
                token_env=config.surfaces.storefront_token_env,
            )
            surfaces.append("storefront_api")
            if not observed:
                for product in truth.products:
                    try:
                        found = storefront.get_product(product.handle)
                    except Exception as exc:  # noqa: BLE001
                        notes.append(f"Storefront API failed for {product.handle}: {exc}")
                        found = None
                    if found:
                        observed[product.handle] = found

        pages_adapter = PublicPagesAdapter(http, config.store.base_url)
        if config.surfaces.fetch_product_pages:
            surfaces.append("public_pages")
            for product in truth.products:
                try:
                    pages[product.handle] = pages_adapter.fetch_product_page(product.handle)
                except Exception as exc:  # noqa: BLE001
                    notes.append(f"Product page fetch failed for {product.handle}: {exc}")

        if not truth.policies.refund_text or not truth.policies.shipping_text:
            refund_text = pages_adapter.fetch_policy_text("refund-policy")
            shipping_text = pages_adapter.fetch_policy_text("shipping-policy")
            truth.policies = merge_fetched_policies(
                truth.policies, refund_text, shipping_text, config.store.currency
            )
            notes.append("Filled missing policy ground truth from public policy pages.")

        findings = run_checks(
            truth=truth,
            observed=observed,
            policy_answers=policy_answers,
            pages=pages,
            enabled=config.checks,
        )

        if storefront and observed:
            findings.extend(_storefront_cross_check(truth, storefront, observed, notes))

        if config.surfaces.probe_legacy_mcp:
            probe = LegacyStorefrontMcpAdapter(http, config.store.base_url).probe()
            surfaces.append("legacy_mcp_probe")
            findings.append(_legacy_finding(probe))
            notes.append(
                "Legacy /api/mcp probe: "
                f"HTTP {probe.get('status_code')}, tools={probe.get('tools') or []}."
            )

        if config.judge.enabled:
            findings.extend(_judge_policies(config, truth.policies.refund_text, truth.policies.shipping_text, policy_answers))

        finished = datetime.now(timezone.utc).isoformat()
        report = Report(
            tool_version=__version__,
            store_name=config.store.name,
            mode=config.mode,
            started_at=started,
            finished_at=finished,
            ground_truth_source=truth.source,
            surfaces=surfaces,
            findings=findings,
            scorecard=score_findings(findings),
            notes=notes,
            judge_enabled=config.judge.enabled,
        )
        output_dir = config.resolve(config.output.dir)
        paths = write_reports(report, output_dir)
        return report, paths
    finally:
        http.close()
        if mock is not None:
            mock.stop()


def _storefront_cross_check(truth, storefront: StorefrontApiAdapter, observed: dict[str, ObservedProduct], notes: list[str]) -> list[Finding]:
    """Record when Storefront API and Catalog MCP disagree with each other."""
    findings: list[Finding] = []
    for product in truth.products:
        try:
            api_product = storefront.get_product(product.handle)
        except Exception as exc:  # noqa: BLE001
            notes.append(f"Storefront cross-check failed for {product.handle}: {exc}")
            continue
        mcp_product = observed.get(product.handle)
        if not api_product or not mcp_product:
            continue
        mcp_prices = {variant.sku: variant.price for variant in mcp_product.variants if variant.sku and variant.price}
        for variant in api_product.variants:
            mcp_price = mcp_prices.get(variant.sku)
            if mcp_price and variant.price and mcp_price.amount_minor != variant.price.amount_minor:
                findings.append(
                    Finding(
                        check_id="protocol.mcp_storefront_price_drift",
                        category="protocol",
                        severity="medium",
                        status="warn",
                        subject=f"{product.handle} / {variant.sku}",
                        expected=variant.price.format(),
                        observed=mcp_price.format(),
                        likely_cause="Catalog MCP and the Storefront API returned different prices for the same SKU.",
                        fix="Treat the merchant export as ground truth and inspect both official surfaces for stale channel data.",
                    )
                )
    return findings


def _legacy_finding(probe: dict) -> Finding:
    tools = probe.get("tools") or []
    status = probe.get("status_code")
    if tools:
        return Finding(
            check_id="protocol.legacy_mcp_still_lists_tools",
            category="protocol",
            severity="medium",
            status="warn",
            subject="/api/mcp",
            expected="Catalog and cart tools removed from /api/mcp",
            observed=f"HTTP {status}; tools: {', '.join(tools)}",
            likely_cause="This store still answers on the retired Storefront MCP path.",
            fix="Point agents at /api/ucp/mcp. Confirm with Shopify's current Storefront MCP migration guide.",
        )
    return Finding(
        check_id="protocol.legacy_mcp_removed",
        category="protocol",
        severity="info",
        status="pass",
        subject="/api/mcp",
        expected="Retired endpoint does not list catalog tools",
        observed=f"HTTP {status}; no catalog tools listed",
        likely_cause="",
        fix="",
    )


def _judge_policies(config: AppConfig, refund_text: str, shipping_text: str, answers: list[ObservedPolicyAnswer]) -> list[Finding]:
    judge = OpenAICompatibleJudge(
        base_url=config.judge.base_url,
        model=config.judge.model,
        api_key_env=config.judge.api_key_env,
        timeout_seconds=config.judge.timeout_seconds,
    )
    findings: list[Finding] = []
    for answer in answers:
        policy = refund_text if "return" in answer.question.lower() or "refund" in answer.question.lower() else shipping_text
        result = judge.judge_policy_answer(answer.question, policy, answer.answer)
        findings.append(
            Finding(
                check_id="policies.llm_judge",
                category="policies",
                severity="medium",
                status="pass" if result.agrees else "fail",
                subject=answer.question,
                expected=policy,
                observed=answer.answer,
                likely_cause="" if result.agrees else result.rationale,
                fix="" if result.agrees else "Review the Ask MCP answer against the published policy.",
                evidence={"rationale": result.rationale},
            )
        )
    return findings
