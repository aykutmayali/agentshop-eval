"""Turn findings into category scores and one overall score.

A single 0-100 number is easy to quote and easy to misuse. The report
always shows category scores so a perfect price check cannot hide a
broken refund answer.
"""

from __future__ import annotations

from agentshop_eval.models import CategoryScore, Finding, Scorecard

CATEGORY_ORDER = (
    "price",
    "availability",
    "variants",
    "policies",
    "facts",
    "theme_html",
    "protocol",
)


def score_findings(findings: list[Finding]) -> Scorecard:
    """Score each category as passed / (passed + failed + warned)."""
    categories: list[CategoryScore] = []
    counts = {"pass": 0, "fail": 0, "warn": 0, "skip": 0, "error": 0}
    for finding in findings:
        counts[finding.status] = counts.get(finding.status, 0) + 1

    weighted_scores: list[float] = []
    for category in CATEGORY_ORDER:
        rows = [finding for finding in findings if finding.category == category]
        if not rows:
            continue
        passed = sum(1 for finding in rows if finding.status == "pass")
        failed = sum(1 for finding in rows if finding.status == "fail")
        warned = sum(1 for finding in rows if finding.status == "warn")
        skipped = sum(1 for finding in rows if finding.status == "skip")
        graded = passed + failed + warned
        score = round((passed / graded) * 100, 1) if graded else 100.0
        categories.append(
            CategoryScore(
                category=category,
                passed=passed,
                failed=failed,
                warned=warned,
                skipped=skipped,
                score=score,
            )
        )
        if graded:
            weighted_scores.append(score)

    overall = round(sum(weighted_scores) / len(weighted_scores), 1) if weighted_scores else 100.0
    return Scorecard(overall=overall, categories=categories, finding_counts=counts)
