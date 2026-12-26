"""Run the enabled checks and return a flat finding list.

New checks belong here: write a function that returns Finding objects, then
call it from `run_checks` behind a config flag.
"""

from __future__ import annotations

from agentshop_eval.checks.availability import check_availability
from agentshop_eval.checks.dawn import check_dawn_sold_out
from agentshop_eval.checks.facts import check_facts
from agentshop_eval.checks.policies import check_policies
from agentshop_eval.checks.price import check_prices
from agentshop_eval.checks.variants import check_variants
from agentshop_eval.config import CheckConfig
from agentshop_eval.models import (
    Finding,
    GroundTruth,
    ObservedPolicyAnswer,
    ObservedProduct,
    PageObservation,
)


def run_checks(
    *,
    truth: GroundTruth,
    observed: dict[str, ObservedProduct],
    policy_answers: list[ObservedPolicyAnswer],
    pages: dict[str, PageObservation],
    enabled: CheckConfig,
) -> list[Finding]:
    """Execute every enabled check in a stable order."""
    findings: list[Finding] = []
    if enabled.price:
        findings.extend(check_prices(truth, observed))
    if enabled.availability:
        findings.extend(check_availability(truth, observed))
    if enabled.variants:
        findings.extend(check_variants(truth, observed))
    if enabled.facts:
        findings.extend(check_facts(truth, observed))
    if enabled.policies:
        findings.extend(check_policies(truth.policies, policy_answers))
    if enabled.dawn_sold_out:
        findings.extend(check_dawn_sold_out(truth, pages))
    return findings
