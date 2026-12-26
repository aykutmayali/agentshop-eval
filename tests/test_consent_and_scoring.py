"""Consent must block live runs. Scores must stay category-honest."""

import pytest

from agentshop_eval.consent import ConsentError, require_consent
from agentshop_eval.models import Finding
from agentshop_eval.scoring import score_findings


def test_offline_does_not_need_consent() -> None:
    require_consent(mode="offline", cli_flag=False, config_flag=False)


def test_live_without_consent_is_blocked() -> None:
    with pytest.raises(ConsentError):
        require_consent(mode="live", cli_flag=False, config_flag=False)


def test_live_with_cli_flag_is_allowed() -> None:
    require_consent(mode="live", cli_flag=True, config_flag=False)


def test_category_score_ignores_skips() -> None:
    findings = [
        Finding("price.match", "price", "info", "pass", "a", "1", "1", "", ""),
        Finding("price.mismatch", "price", "high", "fail", "b", "1", "2", "cause", "fix"),
        Finding("dawn.page_missing", "theme_html", "low", "skip", "c", "", "", "", ""),
    ]
    scorecard = score_findings(findings)
    price = next(item for item in scorecard.categories if item.category == "price")
    assert price.score == 50.0
    theme = next(item for item in scorecard.categories if item.category == "theme_html")
    assert theme.score == 100.0
