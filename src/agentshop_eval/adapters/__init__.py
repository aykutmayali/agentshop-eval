"""Store-surface adapters. Each adapter hides one protocol behind a shared interface."""

from agentshop_eval.adapters.base import AgentSurfaceAdapter
from agentshop_eval.adapters.legacy_mcp import LegacyStorefrontMcpAdapter
from agentshop_eval.adapters.public_pages import PublicPagesAdapter
from agentshop_eval.adapters.storefront_api import StorefrontApiAdapter
from agentshop_eval.adapters.ucp_mcp import UcpMcpAdapter

__all__ = [
    "AgentSurfaceAdapter",
    "LegacyStorefrontMcpAdapter",
    "PublicPagesAdapter",
    "StorefrontApiAdapter",
    "UcpMcpAdapter",
]
