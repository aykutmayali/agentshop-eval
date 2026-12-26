"""Adapter interface for any platform that answers shopping questions.

Shopify is the first implementation. A later WooCommerce or custom-store
adapter should implement this same surface so checks stay unchanged.
"""

from __future__ import annotations

from abc import ABC, abstractmethod

from agentshop_eval.models import ObservedPolicyAnswer, ObservedProduct


class AdapterError(RuntimeError):
    """Raised when a store surface cannot be read."""


class AgentSurfaceAdapter(ABC):
    """Read-only view of what an AI shopping agent can learn from a store."""

    name: str

    @abstractmethod
    def list_tools(self) -> list[str]:
        """Return tool names the surface currently exposes to this client."""

    @abstractmethod
    def get_product(self, handle: str, product_id: str = "") -> ObservedProduct | None:
        """Fetch one product by handle or platform id."""

    @abstractmethod
    def search_products(self, query: str) -> list[ObservedProduct]:
        """Search the catalog the way a shopping agent would."""

    def ask_policy(self, question: str) -> ObservedPolicyAnswer | None:
        """Ask a policy question. Adapters that cannot answer return None."""
        return None
