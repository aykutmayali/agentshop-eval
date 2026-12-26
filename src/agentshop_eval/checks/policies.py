"""Compare Ask MCP policy answers to the merchant's own refund and shipping text.

Policy answers are free text, so the first pass is deterministic: extract
day counts, shipping windows, fees, and countries, then compare those facts.
The optional LLM judge runs only when this pass cannot decide.
"""

from __future__ import annotations

from agentshop_eval.ground_truth.policies import (
    extract_countries,
    extract_day_counts,
    extract_day_range,
    extract_money_amounts,
    mentions_no_international,
)
from agentshop_eval.models import Finding, ObservedPolicyAnswer, PolicyTruth


def check_policies(
    policies: PolicyTruth,
    answers: list[ObservedPolicyAnswer],
) -> list[Finding]:
    """Grade each policy answer against extracted ground-truth facts."""
    findings: list[Finding] = []
    by_question = {answer.question.lower(): answer for answer in answers}

    refund_answer = _find_answer(by_question, ("return", "refund"))
    findings.extend(_check_refund(policies, refund_answer))

    shipping_answer = _find_answer(by_question, ("ship", "shipping", "deliver"))
    findings.extend(_check_shipping(policies, shipping_answer))
    return findings


def _find_answer(
    answers: dict[str, ObservedPolicyAnswer],
    needles: tuple[str, ...],
) -> ObservedPolicyAnswer | None:
    for question, answer in answers.items():
        if any(needle in question for needle in needles):
            return answer
    return None


def _check_refund(policies: PolicyTruth, answer: ObservedPolicyAnswer | None) -> list[Finding]:
    if not policies.refund_text and policies.refund_days is None:
        return [
            Finding(
                check_id="policies.refund_skipped",
                category="policies",
                severity="info",
                status="skip",
                subject="refund policy",
                expected="merchant refund policy",
                observed="No refund policy ground truth was supplied.",
                likely_cause="The config has no refund text and no public policy page was read.",
                fix="Add refund_text to the policies YAML or allow the run to fetch /policies/refund-policy.",
            )
        ]
    if answer is None or not answer.answer.strip():
        return [
            Finding(
                check_id="policies.refund_missing",
                category="policies",
                severity="high",
                status="fail",
                subject="refund policy",
                expected=policies.refund_text or f"{policies.refund_days} days",
                observed="Ask MCP returned no refund answer.",
                likely_cause="Ask MCP is unavailable, the knowledge base is unpublished, or the store did not negotiate `dev.ucp.common.ask`.",
                fix="Publish the refund policy in Sales channels > Agentic > Knowledge base and confirm `ask_business` is listed by tools/list.",
            )
        ]

    findings: list[Finding] = []
    observed_days = extract_day_counts(answer.answer)
    if policies.refund_days is not None:
        if policies.refund_days in observed_days:
            findings.append(
                Finding(
                    check_id="policies.refund_days_match",
                    category="policies",
                    severity="info",
                    status="pass",
                    subject="refund window",
                    expected=f"{policies.refund_days} days",
                    observed=answer.answer,
                    likely_cause="",
                    fix="",
                )
            )
        else:
            findings.append(
                Finding(
                    check_id="policies.refund_days_mismatch",
                    category="policies",
                    severity="high",
                    status="fail",
                    subject="refund window",
                    expected=f"{policies.refund_days} days",
                    observed=answer.answer,
                    likely_cause="Ask MCP quoted a different return window than the merchant refund policy. The knowledge base may be stale or unpublished.",
                    fix="Update the refund policy and the Agentic knowledge base so both state the same return window, then re-run.",
                    evidence={"observed_days": observed_days, "source": answer.source},
                )
            )
    else:
        findings.append(
            Finding(
                check_id="policies.refund_unstructured",
                category="policies",
                severity="low",
                status="warn",
                subject="refund window",
                expected=policies.refund_text,
                observed=answer.answer,
                likely_cause="The refund policy has no extractable day count, so the deterministic check cannot grade the window.",
                fix="Add refund_days to the policies YAML, or enable the optional LLM judge for free-text comparison.",
            )
        )
    return findings


def _check_shipping(policies: PolicyTruth, answer: ObservedPolicyAnswer | None) -> list[Finding]:
    if not policies.shipping_text and not policies.shipping_countries:
        return [
            Finding(
                check_id="policies.shipping_skipped",
                category="policies",
                severity="info",
                status="skip",
                subject="shipping policy",
                expected="merchant shipping policy",
                observed="No shipping policy ground truth was supplied.",
                likely_cause="The config has no shipping text and no public policy page was read.",
                fix="Add shipping_text to the policies YAML or allow the run to fetch /policies/shipping-policy.",
            )
        ]
    if answer is None or not answer.answer.strip():
        return [
            Finding(
                check_id="policies.shipping_missing",
                category="policies",
                severity="high",
                status="fail",
                subject="shipping policy",
                expected=policies.shipping_text,
                observed="Ask MCP returned no shipping answer.",
                likely_cause="Ask MCP is unavailable or the shipping facts are unpublished.",
                fix="Publish shipping facts in the Agentic knowledge base and confirm `ask_business` works.",
            )
        ]

    findings: list[Finding] = []
    observed_countries = extract_countries(answer.answer)
    if policies.shipping_countries:
        missing = [code for code in policies.shipping_countries if code not in observed_countries]
        extra_denial = policies.ships_internationally is False and not mentions_no_international(answer.answer)
        if missing or extra_denial:
            findings.append(
                Finding(
                    check_id="policies.shipping_country_mismatch",
                    category="policies",
                    severity="high",
                    status="fail",
                    subject="shipping countries",
                    expected=", ".join(policies.shipping_countries),
                    observed=answer.answer,
                    likely_cause="Ask MCP omitted a country the merchant ships to, or failed to say that shipping is domestic only.",
                    fix="Align the shipping policy and knowledge base with the countries you actually serve.",
                    evidence={"observed_countries": observed_countries, "missing": missing},
                )
            )
        else:
            findings.append(
                Finding(
                    check_id="policies.shipping_country_match",
                    category="policies",
                    severity="info",
                    status="pass",
                    subject="shipping countries",
                    expected=", ".join(policies.shipping_countries),
                    observed=answer.answer,
                    likely_cause="",
                    fix="",
                )
            )

    if policies.shipping_min_days is not None and policies.shipping_max_days is not None:
        observed_range = extract_day_range(answer.answer)
        expected = f"{policies.shipping_min_days}-{policies.shipping_max_days} days"
        if observed_range == (policies.shipping_min_days, policies.shipping_max_days):
            findings.append(
                Finding(
                    check_id="policies.shipping_window_match",
                    category="policies",
                    severity="info",
                    status="pass",
                    subject="shipping window",
                    expected=expected,
                    observed=answer.answer,
                    likely_cause="",
                    fix="",
                )
            )
        else:
            findings.append(
                Finding(
                    check_id="policies.shipping_window_mismatch",
                    category="policies",
                    severity="medium",
                    status="fail",
                    subject="shipping window",
                    expected=expected,
                    observed=answer.answer,
                    likely_cause="Ask MCP quoted a different delivery window than the shipping policy.",
                    fix="Update the shipping policy and knowledge base to the same delivery window.",
                )
            )

    if policies.shipping_fee is not None:
        expected_major = policies.shipping_fee.format().split()[0]
        observed_amounts = extract_money_amounts(answer.answer)
        if expected_major in observed_amounts or expected_major.rstrip("0").rstrip(".") in observed_amounts:
            findings.append(
                Finding(
                    check_id="policies.shipping_fee_match",
                    category="policies",
                    severity="info",
                    status="pass",
                    subject="shipping fee",
                    expected=policies.shipping_fee.format(),
                    observed=answer.answer,
                    likely_cause="",
                    fix="",
                )
            )
        else:
            findings.append(
                Finding(
                    check_id="policies.shipping_fee_mismatch",
                    category="policies",
                    severity="medium",
                    status="fail",
                    subject="shipping fee",
                    expected=policies.shipping_fee.format(),
                    observed=answer.answer,
                    likely_cause="Ask MCP quoted a different shipping fee than the merchant policy.",
                    fix="Publish the current flat shipping fee in the policy and knowledge base.",
                    evidence={"observed_amounts": observed_amounts},
                )
            )
    return findings
