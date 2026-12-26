"""Match observed variants to ground-truth variants.

SKU is the most stable key. Option combinations are next. Title is a last
resort because agents sometimes rewrite variant titles.
"""

from __future__ import annotations

from agentshop_eval.models import ObservedVariant, VariantTruth


def normalize_token(value: str) -> str:
    """Lowercase and collapse whitespace for option and title comparisons."""
    return " ".join((value or "").strip().lower().split())


def options_equal(left: dict[str, str], right: dict[str, str]) -> bool:
    """Compare option maps without caring about key case or value spacing."""
    if len(left) != len(right):
        return False
    normalized_right = {normalize_token(key): normalize_token(value) for key, value in right.items()}
    for key, value in left.items():
        if normalized_right.get(normalize_token(key)) != normalize_token(value):
            return False
    return True


def match_variant(truth: VariantTruth, observed: list[ObservedVariant]) -> ObservedVariant | None:
    """Find the observed variant that corresponds to one ground-truth variant."""
    if truth.sku:
        for item in observed:
            if item.sku and normalize_token(item.sku) == normalize_token(truth.sku):
                return item
    if truth.options:
        for item in observed:
            if item.options and options_equal(truth.options, item.options):
                return item
    truth_title = normalize_token(truth.title)
    for item in observed:
        if normalize_token(item.title) == truth_title:
            return item
    if len(observed) == 1 and not truth.options:
        return observed[0]
    return None
