"""Assemble a GroundTruth snapshot from the merchant's CSV, JSON, and policy files."""

from __future__ import annotations

from agentshop_eval.config import AppConfig
from agentshop_eval.ground_truth.admin_export import load_admin_export
from agentshop_eval.ground_truth.csv_loader import load_products_csv
from agentshop_eval.ground_truth.policies import load_policies_yaml, policies_from_texts
from agentshop_eval.models import GroundTruth, PolicyTruth


def load_ground_truth(config: AppConfig) -> GroundTruth:
    """Load products and policies from the paths named in the config.

    CSV is preferred. An Admin JSON export is used only when no CSV path
    resolves, or when the operator supplies JSON and no CSV file exists.
    """
    csv_path = config.resolve(config.ground_truth.products_csv)
    products = []
    source_parts: list[str] = []
    if csv_path.is_file():
        products = load_products_csv(csv_path, config.store.currency)
        source_parts.append(str(config.ground_truth.products_csv))
    elif config.ground_truth.admin_export:
        admin_path = config.resolve(config.ground_truth.admin_export)
        products = load_admin_export(admin_path, config.store.currency)
        source_parts.append(str(config.ground_truth.admin_export))
    else:
        raise FileNotFoundError(f"Ground-truth product file not found: {csv_path}")

    policies = PolicyTruth(refund_text="", shipping_text="")
    if config.ground_truth.policies:
        policy_path = config.resolve(config.ground_truth.policies)
        if policy_path.is_file():
            policies = load_policies_yaml(policy_path, config.store.currency)
            source_parts.append(str(config.ground_truth.policies))

    return GroundTruth(
        store_name=config.store.name,
        currency=config.store.currency,
        products=products,
        policies=policies,
        source="; ".join(source_parts),
    )


def merge_fetched_policies(
    current: PolicyTruth,
    refund_text: str,
    shipping_text: str,
    currency: str,
) -> PolicyTruth:
    """Fill empty policy fields from public policy pages fetched during a live run."""
    if current.refund_text and current.shipping_text:
        return current
    fetched = policies_from_texts(
        current.refund_text or refund_text,
        current.shipping_text or shipping_text,
        currency,
    )
    return fetched
