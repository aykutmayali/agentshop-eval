"""Client for Shopify Storefront Catalog MCP and Ask MCP on `/api/ucp/mcp`.

Verified against shopify.dev on 26 Dec 2026:
- Catalog tools `search_catalog`, `lookup_catalog`, and `get_product` live at
  `https://{storedomain}/api/ucp/mcp`.
- Ask MCP exposes `ask_business` on the same endpoint.
- Every request must include `params.arguments.meta.ucp-agent.profile`.
- The older catalog and cart tools on `https://{shop}/api/mcp` were removed.

This adapter does not create carts, start checkout, or complete a purchase.
"""

from __future__ import annotations

from typing import Any

from agentshop_eval.adapters.base import AdapterError, AgentSurfaceAdapter
from agentshop_eval.adapters.normalize import product_from_ucp
from agentshop_eval.http import HttpClient, HttpError
from agentshop_eval.models import ObservedPolicyAnswer, ObservedProduct


class UcpMcpAdapter(AgentSurfaceAdapter):
    """JSON-RPC client for a single store's UCP MCP endpoint."""

    name = "ucp_mcp"

    def __init__(
        self,
        http: HttpClient,
        base_url: str,
        *,
        currency: str,
        catalog_profile: str,
        ask_profile: str,
    ) -> None:
        self.http = http
        self.base_url = base_url.rstrip("/")
        self.endpoint = f"{self.base_url}/api/ucp/mcp"
        self.currency = currency
        self.catalog_profile = catalog_profile
        self.ask_profile = ask_profile
        self._rpc_id = 0

    def discover_profile(self) -> dict[str, Any]:
        """Read the store's public UCP business profile at `/.well-known/ucp`."""
        try:
            payload = self.http.get_json(f"{self.base_url}/.well-known/ucp")
        except (HttpError, ValueError) as exc:
            raise AdapterError(f"Could not read UCP profile: {exc}") from exc
        if not isinstance(payload, dict):
            raise AdapterError("UCP profile was not a JSON object.")
        return payload

    def list_tools(self) -> list[str]:
        """Call MCP `tools/list` with the catalog agent profile."""
        result = self._rpc("tools/list", {"meta": self._meta(self.catalog_profile)}, self.catalog_profile)
        tools = result.get("tools") or []
        names = [str(tool.get("name")) for tool in tools if isinstance(tool, dict) and tool.get("name")]
        return names

    def get_product(self, handle: str, product_id: str = "") -> ObservedProduct | None:
        """Resolve a product by searching its handle, then calling `get_product`.

        Catalog MCP `get_product` takes a product or variant GID, not a handle.
        The adapter searches first so the rest of the tool can stay handle-based,
        which is what the merchant CSV uses.
        """
        product_gid = product_id
        if not product_gid:
            matches = self.search_products(handle)
            for match in matches:
                if match.handle == handle or handle in (match.url or ""):
                    product_gid = match.id
                    break
            if not product_gid and matches:
                product_gid = matches[0].id
        if not product_gid:
            return None
        result = self._call_tool(
            "get_product",
            {"catalog": {"id": product_gid}},
            profile=self.catalog_profile,
        )
        product = (result.get("structuredContent") or {}).get("product")
        if not isinstance(product, dict):
            return None
        observed = product_from_ucp(product, self.currency, self.name)
        if not observed.handle:
            observed.handle = handle
        return observed

    def search_products(self, query: str) -> list[ObservedProduct]:
        """Call `search_catalog` with a free-text query."""
        result = self._call_tool(
            "search_catalog",
            {"catalog": {"query": query, "pagination": {"limit": 10}}},
            profile=self.catalog_profile,
        )
        products = (result.get("structuredContent") or {}).get("products") or []
        return [
            product_from_ucp(item, self.currency, self.name)
            for item in products
            if isinstance(item, dict)
        ]

    def lookup(self, ids: list[str]) -> list[ObservedProduct]:
        """Call `lookup_catalog` for up to 10 product or variant GIDs."""
        if not ids:
            return []
        result = self._call_tool(
            "lookup_catalog",
            {"catalog": {"ids": ids[:10]}},
            profile=self.catalog_profile,
        )
        products = (result.get("structuredContent") or {}).get("products") or []
        return [
            product_from_ucp(item, self.currency, self.name)
            for item in products
            if isinstance(item, dict)
        ]

    def ask_policy(self, question: str) -> ObservedPolicyAnswer | None:
        """Call Ask MCP `ask_business` and read `structuredContent.answer.plain`."""
        try:
            result = self._call_tool(
                "ask_business",
                {"ask": {"query": question, "context": {"language": "en"}}},
                profile=self.ask_profile,
            )
        except AdapterError:
            return None
        structured = result.get("structuredContent") or {}
        answer = ((structured.get("answer") or {}).get("plain")) or ""
        if not answer:
            # Some MCP servers also put a text representation in result.content.
            for block in result.get("content") or []:
                if isinstance(block, dict) and block.get("type") == "text":
                    answer = str(block.get("text") or "")
                    break
        return ObservedPolicyAnswer(
            question=question,
            answer=str(answer),
            source=self.name,
            links=list(structured.get("links") or []),
        )

    def _meta(self, profile: str) -> dict[str, Any]:
        return {"ucp-agent": {"profile": profile}}

    def _call_tool(self, name: str, arguments: dict[str, Any], profile: str) -> dict[str, Any]:
        payload = dict(arguments)
        payload["meta"] = self._meta(profile)
        return self._rpc("tools/call", {"name": name, "arguments": payload}, profile)

    def _rpc(self, method: str, params: dict[str, Any], profile: str) -> dict[str, Any]:
        self._rpc_id += 1
        body = {"jsonrpc": "2.0", "id": self._rpc_id, "method": method, "params": params}
        try:
            response = self.http.post_json(self.endpoint, body)
        except HttpError as exc:
            raise AdapterError(str(exc)) from exc
        if not isinstance(response, dict):
            raise AdapterError(f"{method} returned a non-object response.")
        if response.get("error"):
            raise AdapterError(f"{method} JSON-RPC error: {response['error']}")
        result = response.get("result")
        if not isinstance(result, dict):
            raise AdapterError(f"{method} response had no result object.")
        return result
