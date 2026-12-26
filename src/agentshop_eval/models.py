"""Shared data shapes for ground truth, agent observations, findings, and scores.

Keeping these as plain dataclasses (instead of dicts) makes the comparison
code readable and lets tests construct cases without spinning up HTTP.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from decimal import Decimal
from typing import Any, Literal

Severity = Literal["high", "medium", "low", "info"]
FindingStatus = Literal["pass", "fail", "warn", "skip", "error"]
Category = Literal[
    "price",
    "availability",
    "variants",
    "policies",
    "facts",
    "theme_html",
    "protocol",
]


@dataclass(frozen=True)
class Money:
    """A price stored in minor units so equality checks stay exact.

    Shopify Catalog MCP returns `amount` in minor units (1899 means 18.99).
    Product CSV and the Storefront API return decimal strings. Converting
    everything to minor units avoids float rounding in the price check.
    """

    amount_minor: int
    currency: str

    def format(self) -> str:
        """Render a human-readable amount for reports."""
        digits = currency_minor_digits(self.currency)
        if digits == 0:
            return f"{self.amount_minor} {self.currency}"
        scale = Decimal(10) ** digits
        major = (Decimal(self.amount_minor) / scale).quantize(Decimal(10) ** -digits)
        return f"{major} {self.currency}"


def currency_minor_digits(currency: str) -> int:
    """Return ISO 4217 minor-unit digits for currencies this tool is likely to see.

    Unknown codes default to 2, which is correct for USD, EUR, GBP, CAD, and
    most store currencies. Zero-decimal currencies must not be multiplied by 100.
    """
    code = currency.upper()
    if code in {"JPY", "KRW", "VND", "CLP", "ISK"}:
        return 0
    if code in {"BHD", "JOD", "KWD", "OMR", "TND"}:
        return 3
    return 2


@dataclass
class VariantTruth:
    """One sellable variant from the merchant export."""

    sku: str
    title: str
    options: dict[str, str]
    price: Money
    compare_at: Money | None
    inventory_qty: int | None
    inventory_policy: str
    inventory_tracked: bool
    available: bool
    variant_id: str = ""


@dataclass
class ProductTruth:
    """One product from the merchant export, with its variants."""

    handle: str
    title: str
    description: str
    vendor: str
    product_type: str
    tags: list[str]
    status: str
    published: bool
    variants: list[VariantTruth]
    product_id: str = ""

    def any_available(self) -> bool:
        """A product is in stock when at least one variant can be sold."""
        return any(variant.available for variant in self.variants)


@dataclass
class PolicyTruth:
    """Store policies used as ground truth for Ask MCP answers."""

    refund_text: str
    shipping_text: str
    refund_days: int | None = None
    shipping_countries: list[str] = field(default_factory=list)
    shipping_min_days: int | None = None
    shipping_max_days: int | None = None
    shipping_fee: Money | None = None
    ships_internationally: bool | None = None


@dataclass
class GroundTruth:
    """Snapshot of what the merchant says is true at evaluation time."""

    store_name: str
    currency: str
    products: list[ProductTruth]
    policies: PolicyTruth
    source: str

    def product_by_handle(self, handle: str) -> ProductTruth | None:
        """Look up a product by its URL handle."""
        for product in self.products:
            if product.handle == handle:
                return product
        return None


@dataclass
class ObservedVariant:
    """One variant as returned by an agent surface or the Storefront API."""

    id: str
    sku: str
    title: str
    options: dict[str, str]
    price: Money | None
    available: bool | None
    source: str


@dataclass
class ObservedProduct:
    """One product as an AI shopping agent would see it."""

    id: str
    handle: str
    title: str
    description: str
    vendor: str
    product_type: str
    variants: list[ObservedVariant]
    source: str
    url: str = ""
    raw: dict[str, Any] = field(default_factory=dict)


@dataclass
class ObservedPolicyAnswer:
    """A free-text policy answer from Ask MCP or a fallback page."""

    question: str
    answer: str
    source: str
    links: list[dict[str, Any]] = field(default_factory=list)


@dataclass
class PageObservation:
    """Raw storefront HTML used for the Dawn hidden Sold out check and JSON-LD."""

    handle: str
    url: str
    html: str
    json_ld: list[dict[str, Any]] = field(default_factory=list)


@dataclass
class Finding:
    """One comparison result: what differed, why it likely happened, and the fix."""

    check_id: str
    category: Category
    severity: Severity
    status: FindingStatus
    subject: str
    expected: str
    observed: str
    likely_cause: str
    fix: str
    evidence: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        """Serialize for JSON reports."""
        return asdict(self)


@dataclass
class CategoryScore:
    """Pass rate for one report category."""

    category: str
    passed: int
    failed: int
    warned: int
    skipped: int
    score: float


@dataclass
class Scorecard:
    """Overall and per-category scores. Category scores are the honest view."""

    overall: float
    categories: list[CategoryScore]
    finding_counts: dict[str, int]


@dataclass
class Report:
    """The full evaluation result written to disk."""

    tool_version: str
    store_name: str
    mode: str
    started_at: str
    finished_at: str
    ground_truth_source: str
    surfaces: list[str]
    findings: list[Finding]
    scorecard: Scorecard
    notes: list[str] = field(default_factory=list)
    judge_enabled: bool = False

    def to_dict(self) -> dict[str, Any]:
        """Serialize the report for JSON output."""
        return {
            "tool_version": self.tool_version,
            "store_name": self.store_name,
            "mode": self.mode,
            "started_at": self.started_at,
            "finished_at": self.finished_at,
            "ground_truth_source": self.ground_truth_source,
            "surfaces": self.surfaces,
            "judge_enabled": self.judge_enabled,
            "notes": self.notes,
            "scorecard": {
                "overall": self.scorecard.overall,
                "finding_counts": self.scorecard.finding_counts,
                "categories": [asdict(item) for item in self.scorecard.categories],
            },
            "findings": [finding.to_dict() for finding in self.findings],
        }
