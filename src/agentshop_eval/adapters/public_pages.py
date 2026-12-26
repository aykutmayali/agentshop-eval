"""Fetch public product HTML, JSON-LD, and policy pages from a consenting store.

These pages are not the agent MCP surface. They are used for two jobs:
1. The Dawn hidden Sold out check, which is an HTML problem.
2. Optional policy-page ground truth when the operator did not paste policy text.
"""

from __future__ import annotations

import json
import re
from html.parser import HTMLParser
from typing import Any

from agentshop_eval.http import HttpClient
from agentshop_eval.models import PageObservation

JSON_LD_RE = re.compile(
    r'<script[^>]*type=["\']application/ld\+json["\'][^>]*>(.*?)</script>',
    re.IGNORECASE | re.DOTALL,
)


class _TextExtractor(HTMLParser):
    """Collect visible-ish text from a policy page."""

    def __init__(self) -> None:
        super().__init__()
        self.parts: list[str] = []
        self._skip = False

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag in {"script", "style"}:
            self._skip = True

    def handle_endtag(self, tag: str) -> None:
        if tag in {"script", "style"}:
            self._skip = False

    def handle_data(self, data: str) -> None:
        if not self._skip:
            self.parts.append(data)


def extract_json_ld(html: str) -> list[dict[str, Any]]:
    """Parse JSON-LD blocks from a product page. Invalid blocks are skipped."""
    blocks: list[dict[str, Any]] = []
    for raw in JSON_LD_RE.findall(html or ""):
        try:
            payload = json.loads(raw)
        except json.JSONDecodeError:
            continue
        if isinstance(payload, list):
            blocks.extend(item for item in payload if isinstance(item, dict))
        elif isinstance(payload, dict):
            blocks.append(payload)
    return blocks


def html_to_text(html: str) -> str:
    """Strip tags from a policy page so extractors can read the body."""
    parser = _TextExtractor()
    parser.feed(html or "")
    return " ".join("".join(parser.parts).split())


class PublicPagesAdapter:
    """GET public storefront pages. No authentication is required."""

    name = "public_pages"

    def __init__(self, http: HttpClient, base_url: str) -> None:
        self.http = http
        self.base_url = base_url.rstrip("/")

    def fetch_product_page(self, handle: str) -> PageObservation:
        """Download `/products/{handle}` and extract JSON-LD."""
        url = f"{self.base_url}/products/{handle}"
        html = self.http.get_text(url)
        return PageObservation(handle=handle, url=url, html=html, json_ld=extract_json_ld(html))

    def fetch_policy_text(self, policy_handle: str) -> str:
        """Download a public policy page such as `/policies/refund-policy`."""
        url = f"{self.base_url}/policies/{policy_handle}"
        html = self.http.get_text(url)
        return html_to_text(html)
