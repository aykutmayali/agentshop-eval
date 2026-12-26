"""Small HTTP helper that honors Shopify rate-limit headers and never retries blindly.

Live Catalog MCP and Storefront API calls can return 429. The auth docs say
to read Retry-After instead of hard-coding a budget, so this client waits
that many seconds and retries a limited number of times.
"""

from __future__ import annotations

import time
from typing import Any

import httpx


class HttpError(RuntimeError):
    """Raised when a store request fails after retries."""


class HttpClient:
    """JSON and HTML fetcher used by every live adapter."""

    def __init__(
        self,
        *,
        timeout: float = 20.0,
        pause_seconds: float = 0.2,
        max_retries: int = 3,
        user_agent: str = "AgentShopEval/0.1 (+https://aykutmayali.com/agentshop-eval/)",
    ) -> None:
        self.pause_seconds = pause_seconds
        self.max_retries = max_retries
        self._client = httpx.Client(
            timeout=timeout,
            headers={"User-Agent": user_agent, "Accept": "application/json, text/html"},
            follow_redirects=True,
        )
        self.request_count = 0

    def close(self) -> None:
        """Release the underlying connection pool."""
        self._client.close()

    def __enter__(self) -> HttpClient:
        return self

    def __exit__(self, *args: object) -> None:
        self.close()

    def request(
        self,
        method: str,
        url: str,
        *,
        json: dict[str, Any] | None = None,
        headers: dict[str, str] | None = None,
        expect_json: bool = True,
    ) -> httpx.Response:
        """Send one request, pausing between calls and honoring Retry-After."""
        last_error: Exception | None = None
        for attempt in range(self.max_retries + 1):
            if self.request_count and self.pause_seconds:
                time.sleep(self.pause_seconds)
            self.request_count += 1
            try:
                response = self._client.request(method, url, json=json, headers=headers)
            except httpx.HTTPError as exc:
                last_error = exc
                time.sleep(min(2**attempt, 8))
                continue
            if response.status_code == 429 and attempt < self.max_retries:
                retry_after = response.headers.get("Retry-After", "1")
                try:
                    wait = float(retry_after)
                except ValueError:
                    wait = 1.0
                time.sleep(max(wait, 0.5))
                continue
            if expect_json and response.status_code >= 400:
                raise HttpError(
                    f"{method} {url} failed with HTTP {response.status_code}: {response.text[:400]}"
                )
            return response
        raise HttpError(f"{method} {url} failed after retries: {last_error}")

    def get_text(self, url: str) -> str:
        """Fetch a public HTML or text page. 404 returns empty string."""
        response = self.request("GET", url, expect_json=False)
        if response.status_code == 404:
            return ""
        if response.status_code >= 400:
            raise HttpError(f"GET {url} failed with HTTP {response.status_code}")
        return response.text

    def get_json(self, url: str) -> Any:
        """Fetch and decode a JSON document."""
        response = self.request("GET", url, expect_json=True)
        return response.json()

    def post_json(
        self,
        url: str,
        payload: dict[str, Any],
        headers: dict[str, str] | None = None,
    ) -> Any:
        """POST JSON and decode the JSON response."""
        merged = {"Content-Type": "application/json"}
        if headers:
            merged.update(headers)
        response = self.request("POST", url, json=payload, headers=merged, expect_json=True)
        return response.json()
