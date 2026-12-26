"""Read-only Storefront API client used as a second official product surface.

Verified against shopify.dev on 26 Dec 2026:
- Endpoint: `https://{store_name}.myshopify.com/api/2026-10/graphql.json`
- Public token header: `X-Shopify-Storefront-Access-Token`
- Tokenless access can read products and collections, with a complexity cap.
- `shop.refundPolicy` and `shop.shippingPolicy` expose policy body text.

This adapter never writes carts or checkouts.
"""

from __future__ import annotations

import os
from typing import Any

from agentshop_eval.adapters.base import AdapterError, AgentSurfaceAdapter
from agentshop_eval.adapters.normalize import product_from_storefront
from agentshop_eval.http import HttpClient, HttpError
from agentshop_eval.models import ObservedPolicyAnswer, ObservedProduct

PRODUCT_QUERY = """
query ProductByHandle($handle: String!) {
  product(handle: $handle) {
    id
    handle
    title
    description
    vendor
    productType
    availableForSale
    onlineStoreUrl
    variants(first: 100) {
      edges {
        node {
          id
          sku
          title
          availableForSale
          price { amount currencyCode }
          selectedOptions { name value }
        }
      }
    }
  }
}
"""

SEARCH_QUERY = """
query SearchProducts($query: String!) {
  search(query: $query, first: 10, types: PRODUCT) {
    edges {
      node {
        ... on Product {
          id
          handle
          title
          description
          vendor
          productType
          onlineStoreUrl
          variants(first: 50) {
            edges {
              node {
                id
                sku
                title
                availableForSale
                price { amount currencyCode }
                selectedOptions { name value }
              }
            }
          }
        }
      }
    }
  }
}
"""

SHOP_POLICIES_QUERY = """
query ShopPolicies {
  shop {
    name
    refundPolicy { title body url }
    shippingPolicy { title body url }
  }
}
"""


class StorefrontApiAdapter(AgentSurfaceAdapter):
    """GraphQL Storefront API reader for one shop."""

    name = "storefront_api"

    def __init__(
        self,
        http: HttpClient,
        shop_domain: str,
        *,
        currency: str,
        api_version: str,
        token_env: str,
    ) -> None:
        self.http = http
        host = shop_domain.replace("https://", "").replace("http://", "").strip("/")
        self.endpoint = f"https://{host}/api/{api_version}/graphql.json"
        # Offline mock servers are reached by full base URL, not a myshopify host.
        if shop_domain.startswith("http://") or shop_domain.startswith("https://"):
            self.endpoint = f"{shop_domain.rstrip('/')}/api/{api_version}/graphql.json"
        self.currency = currency
        self.token = os.environ.get(token_env, "")

    def list_tools(self) -> list[str]:
        """Storefront API is GraphQL, not MCP, so it has no tool list."""
        return ["product", "search", "shop"]

    def get_product(self, handle: str, product_id: str = "") -> ObservedProduct | None:
        """Query `product(handle:)` and normalize the node."""
        data = self._graphql(PRODUCT_QUERY, {"handle": handle})
        node = data.get("product")
        if not isinstance(node, dict):
            return None
        return product_from_storefront(node, self.currency)

    def search_products(self, query: str) -> list[ObservedProduct]:
        """Use Storefront search as a fallback discovery path."""
        data = self._graphql(SEARCH_QUERY, {"query": query})
        edges = ((data.get("search") or {}).get("edges")) or []
        products: list[ObservedProduct] = []
        for edge in edges:
            node = edge.get("node") if isinstance(edge, dict) else None
            if isinstance(node, dict) and node.get("handle"):
                products.append(product_from_storefront(node, self.currency))
        return products

    def fetch_shop_policies(self) -> dict[str, str]:
        """Read refund and shipping policy bodies from the Shop object."""
        data = self._graphql(SHOP_POLICIES_QUERY, {})
        shop = data.get("shop") or {}
        refund = shop.get("refundPolicy") or {}
        shipping = shop.get("shippingPolicy") or {}
        return {
            "refund_text": str(refund.get("body") or ""),
            "shipping_text": str(shipping.get("body") or ""),
        }

    def ask_policy(self, question: str) -> ObservedPolicyAnswer | None:
        """Storefront API has no Ask tool. Policy text is ground truth, not an answer."""
        return None

    def _graphql(self, query: str, variables: dict[str, Any]) -> dict[str, Any]:
        headers = {"Content-Type": "application/json"}
        if self.token:
            headers["X-Shopify-Storefront-Access-Token"] = self.token
        try:
            payload = self.http.post_json(
                self.endpoint,
                {"query": query, "variables": variables},
                headers=headers,
            )
        except HttpError as exc:
            raise AdapterError(str(exc)) from exc
        if payload.get("errors"):
            raise AdapterError(f"Storefront API errors: {payload['errors']}")
        data = payload.get("data")
        if not isinstance(data, dict):
            raise AdapterError("Storefront API response had no data object.")
        return data
