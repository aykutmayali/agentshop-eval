"""Load and validate the YAML config that drives a run.

The config is the operator's contract with the tool: which store, which
ground-truth files, which surfaces to query, and whether consent was given.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml


class ConfigError(ValueError):
    """Raised when the YAML config is missing required fields."""


# Documented Shopify example profiles, read from shopify.dev on 26 Dec 2026.
# Catalog tools: https://shopify.dev/docs/agents/catalog/storefront-catalog
# Ask tool: https://shopify.dev/docs/agents/ask
DEFAULT_CATALOG_PROFILE = (
    "https://shopify.dev/ucp/agent-profiles/2026-08-25/valid-with-capabilities.json"
)
DEFAULT_ASK_PROFILE = "https://shopify.dev/ucp/agent-profiles/examples/draft/ask.json"
DEFAULT_STOREFRONT_API_VERSION = "2026-10"


@dataclass
class StoreConfig:
    """Where the store lives and how to reach its public surfaces."""

    name: str
    domain: str
    base_url: str
    currency: str = "USD"


@dataclass
class GroundTruthConfig:
    """Merchant-owned files that define the correct answers."""

    products_csv: Path
    policies: Path | None = None
    admin_export: Path | None = None


@dataclass
class SurfaceConfig:
    """Which agent surfaces to query and how to authenticate."""

    ucp_mcp: bool = True
    storefront_api: bool = False
    storefront_api_version: str = DEFAULT_STOREFRONT_API_VERSION
    storefront_token_env: str = "SHOPIFY_STOREFRONT_TOKEN"
    catalog_profile: str = DEFAULT_CATALOG_PROFILE
    ask_profile: str = DEFAULT_ASK_PROFILE
    probe_legacy_mcp: bool = True
    fetch_product_pages: bool = True
    request_pause_seconds: float = 0.2


@dataclass
class CheckConfig:
    """Toggle individual checks without editing code."""

    price: bool = True
    availability: bool = True
    variants: bool = True
    policies: bool = True
    facts: bool = True
    dawn_sold_out: bool = True


@dataclass
class JudgeConfig:
    """Optional LLM-as-judge. Off by default so a run needs no API key."""

    enabled: bool = False
    base_url: str = "https://api.openai.com/v1"
    model: str = "gpt-4o-mini"
    api_key_env: str = "OPENAI_API_KEY"
    timeout_seconds: float = 30.0


@dataclass
class OutputConfig:
    """Where reports are written."""

    dir: Path = Path("reports")


@dataclass
class AppConfig:
    """Fully resolved configuration for one evaluation run."""

    mode: str
    store: StoreConfig
    ground_truth: GroundTruthConfig
    surfaces: SurfaceConfig = field(default_factory=SurfaceConfig)
    checks: CheckConfig = field(default_factory=CheckConfig)
    judge: JudgeConfig = field(default_factory=JudgeConfig)
    output: OutputConfig = field(default_factory=OutputConfig)
    consent: bool = False
    use_mock_server: bool = False
    mock_host: str = "127.0.0.1"
    mock_port: int = 8765
    config_path: Path | None = None

    def resolve(self, path: Path) -> Path:
        """Resolve a config-relative path against the config file's directory."""
        if path.is_absolute():
            return path
        base = self.config_path.parent if self.config_path else Path.cwd()
        return (base / path).resolve()


def _as_path(value: Any) -> Path | None:
    if value in (None, ""):
        return None
    return Path(str(value))


def load_config(path: str | Path) -> AppConfig:
    """Read a YAML config file and fill in documented defaults."""
    config_path = Path(path).resolve()
    if not config_path.is_file():
        raise ConfigError(f"Config file not found: {config_path}")
    raw = yaml.safe_load(config_path.read_text(encoding="utf-8")) or {}
    if not isinstance(raw, dict):
        raise ConfigError("Config root must be a mapping.")

    mode = str(raw.get("mode") or "offline").strip().lower()
    if mode not in {"offline", "live"}:
        raise ConfigError("mode must be 'offline' or 'live'.")

    store_raw = raw.get("store") or {}
    if not store_raw.get("name"):
        raise ConfigError("store.name is required.")
    domain = str(store_raw.get("domain") or "").strip()
    base_url = str(store_raw.get("base_url") or "").strip()
    if not base_url and domain:
        base_url = f"https://{domain}"
    if not base_url:
        raise ConfigError("store.base_url or store.domain is required.")

    gt_raw = raw.get("ground_truth") or {}
    products_csv = _as_path(gt_raw.get("products_csv"))
    if products_csv is None:
        raise ConfigError("ground_truth.products_csv is required.")

    surfaces_raw = raw.get("surfaces") or raw.get("agent_surface") or {}
    checks_raw = raw.get("checks") or {}
    judge_raw = raw.get("judge") or {}
    output_raw = raw.get("output") or {}
    consent_raw = raw.get("consent") or {}

    config = AppConfig(
        mode=mode,
        store=StoreConfig(
            name=str(store_raw["name"]),
            domain=domain or base_url.replace("https://", "").replace("http://", ""),
            base_url=base_url.rstrip("/"),
            currency=str(store_raw.get("currency") or raw.get("currency") or "USD"),
        ),
        ground_truth=GroundTruthConfig(
            products_csv=products_csv,
            policies=_as_path(gt_raw.get("policies")),
            admin_export=_as_path(gt_raw.get("admin_export")),
        ),
        surfaces=SurfaceConfig(
            ucp_mcp=bool(surfaces_raw.get("ucp_mcp", True)),
            storefront_api=bool(surfaces_raw.get("storefront_api", False)),
            storefront_api_version=str(
                surfaces_raw.get("storefront_api_version") or DEFAULT_STOREFRONT_API_VERSION
            ),
            storefront_token_env=str(
                surfaces_raw.get("storefront_token_env") or "SHOPIFY_STOREFRONT_TOKEN"
            ),
            catalog_profile=str(surfaces_raw.get("catalog_profile") or DEFAULT_CATALOG_PROFILE),
            ask_profile=str(surfaces_raw.get("ask_profile") or DEFAULT_ASK_PROFILE),
            probe_legacy_mcp=bool(surfaces_raw.get("probe_legacy_mcp", True)),
            fetch_product_pages=bool(surfaces_raw.get("fetch_product_pages", True)),
            request_pause_seconds=float(surfaces_raw.get("request_pause_seconds", 0.2)),
        ),
        checks=CheckConfig(
            price=bool(checks_raw.get("price", True)),
            availability=bool(checks_raw.get("availability", True)),
            variants=bool(checks_raw.get("variants", True)),
            policies=bool(checks_raw.get("policies", True)),
            facts=bool(checks_raw.get("facts", True)),
            dawn_sold_out=bool(checks_raw.get("dawn_sold_out", True)),
        ),
        judge=JudgeConfig(
            enabled=bool(judge_raw.get("enabled", False)),
            base_url=str(judge_raw.get("base_url") or "https://api.openai.com/v1"),
            model=str(judge_raw.get("model") or "gpt-4o-mini"),
            api_key_env=str(judge_raw.get("api_key_env") or "OPENAI_API_KEY"),
            timeout_seconds=float(judge_raw.get("timeout_seconds", 30.0)),
        ),
        output=OutputConfig(dir=_as_path(output_raw.get("dir")) or Path("reports")),
        consent=bool(
            consent_raw.get("i_own_or_have_consent", False)
            if isinstance(consent_raw, dict)
            else consent_raw
        ),
        use_mock_server=bool(raw.get("use_mock_server", mode == "offline")),
        mock_host=str(raw.get("mock_host") or "127.0.0.1"),
        mock_port=int(raw.get("mock_port") or 8765),
        config_path=config_path,
    )
    return config
