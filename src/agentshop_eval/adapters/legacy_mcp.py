"""Isolated probe for the retired Storefront MCP path `/api/mcp`.

Shopify's migration page, read on 26 Dec 2026, states that catalog and cart
tools on `https://{shop}/api/mcp` were removed and replaced by UCP at
`/api/ucp/mcp`. This adapter does not call historical tool names as if they
still worked. It only records whether the old path still answers, so a
report can say "legacy endpoint gone" or "legacy endpoint still responding".
"""

from __future__ import annotations

from typing import Any

from agentshop_eval.http import HttpClient


class LegacyStorefrontMcpAdapter:
    """Probe `/api/mcp` without assuming any tool still exists there."""

    name = "legacy_storefront_mcp"

    def __init__(self, http: HttpClient, base_url: str) -> None:
        self.http = http
        self.endpoint = f"{base_url.rstrip('/')}/api/mcp"

    def probe(self) -> dict[str, Any]:
        """POST a minimal JSON-RPC `tools/list` and record the outcome.

        A 404 or JSON-RPC error is the expected modern result. A tool list
        would mean this store still exposes the retired surface, which the
        report should flag for a human to inspect. The probe does not invoke
        catalog or cart tools.
        """
        body = {"jsonrpc": "2.0", "id": 1, "method": "tools/list", "params": {}}
        try:
            response = self.http.request(
                "POST",
                self.endpoint,
                json=body,
                headers={"Content-Type": "application/json"},
                expect_json=False,
            )
        except Exception as exc:  # noqa: BLE001 - probe must never crash a run
            return {
                "endpoint": self.endpoint,
                "reachable": False,
                "status_code": None,
                "detail": str(exc),
                "tools": [],
            }
        tools: list[str] = []
        detail = response.text[:300]
        if response.headers.get("content-type", "").startswith("application/json"):
            try:
                payload = response.json()
                result = payload.get("result") or {}
                tools = [
                    str(tool.get("name"))
                    for tool in (result.get("tools") or [])
                    if isinstance(tool, dict)
                ]
                if payload.get("error"):
                    detail = str(payload["error"])
            except ValueError:
                pass
        return {
            "endpoint": self.endpoint,
            "reachable": response.status_code < 500,
            "status_code": response.status_code,
            "detail": detail,
            "tools": tools,
        }
