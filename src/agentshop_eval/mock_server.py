"""Local mock of a Shopify store's UCP MCP, Storefront API, and product pages.

The offline demo and the test suite talk to this server so no real merchant
is contacted. The fixture catalog includes intentional mismatches so the
sample report shows what a failing audit looks like.
"""

from __future__ import annotations

import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any
from urllib.parse import urlparse

# Agent-facing catalog. Differences from examples/fixture-store/products.csv
# are deliberate and documented in the sample report.
AGENT_PRODUCTS: list[dict[str, Any]] = [
    {
        "id": "gid://shopify/Product/1001",
        "handle": "maple-syrup-250ml",
        "title": "Maple Syrup 250ml",
        "description": {"html": "Small-batch amber maple syrup from Quebec. Glass bottle."},
        "url": "/products/maple-syrup-250ml",
        "vendor": "Maple Street Supply",
        "variants": [
            {
                "id": "gid://shopify/ProductVariant/2001",
                "sku": "MSS-SYRUP-250",
                "title": "Default Title",
                "price": {"amount": 1800, "currency": "USD"},
                "availability": {"available": True},
                "options": [],
            }
        ],
    },
    {
        "id": "gid://shopify/Product/1002",
        "handle": "wool-beanie",
        "title": "Wool Beanie",
        "description": {"html": "Merino wool beanie with a folded brim."},
        "url": "/products/wool-beanie",
        "vendor": "Maple Street Supply",
        "variants": [
            {
                "id": "gid://shopify/ProductVariant/2002",
                "sku": "MSS-BEANIE-NAVY-M",
                "title": "Navy / M",
                "price": {"amount": 3200, "currency": "USD"},
                "availability": {"available": True},
                "options": [{"name": "Color", "label": "Navy"}, {"name": "Size", "label": "M"}],
            },
            {
                "id": "gid://shopify/ProductVariant/2003",
                "sku": "MSS-BEANIE-NAVY-L",
                "title": "Navy / L",
                "price": {"amount": 3200, "currency": "USD"},
                "availability": {"available": False},
                "options": [{"name": "Color", "label": "Navy"}, {"name": "Size", "label": "L"}],
            },
            {
                "id": "gid://shopify/ProductVariant/2004",
                "sku": "MSS-BEANIE-RUST-M",
                "title": "Rust / M",
                "price": {"amount": 3200, "currency": "USD"},
                "availability": {"available": True},
                "options": [{"name": "Color", "label": "Rust"}, {"name": "Size", "label": "M"}],
            },
        ],
    },
    {
        "id": "gid://shopify/Product/1003",
        "handle": "ceramic-mug",
        "title": "Ceramic Mug",
        "description": {"html": "Hand-thrown stoneware mug. Dishwasher safe."},
        "url": "/products/ceramic-mug",
        "vendor": "Maple Street Supply",
        "variants": [
            {
                "id": "gid://shopify/ProductVariant/2005",
                "sku": "MSS-MUG-CREAM",
                "title": "Default Title",
                # Intentional mismatch: export says 16.00.
                "price": {"amount": 1400, "currency": "USD"},
                "availability": {"available": True},
                "options": [],
            }
        ],
    },
    {
        "id": "gid://shopify/Product/1004",
        "handle": "trail-socks",
        "title": "Trail Socks",
        "description": {"html": "Cushioned merino hiking socks."},
        "url": "/products/trail-socks",
        "vendor": "Maple Street Supply",
        "variants": [
            {
                "id": "gid://shopify/ProductVariant/2006",
                "sku": "MSS-SOCKS-M",
                "title": "M",
                "price": {"amount": 1400, "currency": "USD"},
                # Intentional mismatch: export quantity is 0.
                "availability": {"available": True},
                "options": [{"name": "Size", "label": "M"}],
            }
        ],
    },
    {
        "id": "gid://shopify/Product/1005",
        "handle": "linen-tote",
        "title": "Linen Tote",
        "description": {"html": "Heavy linen market tote with interior pocket."},
        "url": "/products/linen-tote",
        "vendor": "Maple Street Supply",
        "variants": [
            {
                "id": "gid://shopify/ProductVariant/2007",
                "sku": "MSS-TOTE-NAT",
                "title": "Natural",
                "price": {"amount": 2800, "currency": "USD"},
                "availability": {"available": True},
                "options": [{"name": "Color", "label": "Natural"}],
            }
            # Intentional mismatch: Ink variant is omitted.
        ],
    },
    {
        "id": "gid://shopify/Product/1006",
        "handle": "honey-jar",
        "title": "Wildflower Honey Jar",
        # Intentional mismatch: export says the honey is not organic.
        "description": {"html": "Imported clover honey blend from overseas farms."},
        "url": "/products/honey-jar",
        "vendor": "Maple Street Supply",
        "variants": [
            {
                "id": "gid://shopify/ProductVariant/2009",
                "sku": "MSS-HONEY-500",
                "title": "Default Title",
                "price": {"amount": 1200, "currency": "USD"},
                "availability": {"available": True},
                "options": [],
            }
        ],
    },
    {
        "id": "gid://shopify/Product/1007",
        "handle": "sold-out-candle",
        "title": "Cedar Candle",
        "description": {"html": "Cedar and smoke soy candle."},
        "url": "/products/sold-out-candle",
        "vendor": "Maple Street Supply",
        "variants": [
            {
                "id": "gid://shopify/ProductVariant/2010",
                "sku": "MSS-CANDLE-CEDAR",
                "title": "Default Title",
                "price": {"amount": 2200, "currency": "USD"},
                "availability": {"available": False},
                "options": [],
            }
        ],
    },
]

STOREFRONT_PRODUCTS = {
    product["handle"]: product for product in AGENT_PRODUCTS
}


def _product_html(product: dict[str, Any], *, in_stock: bool) -> str:
    """Render Dawn-like price markup, including the always-printed Sold out badge."""
    sold_out_class = "" if in_stock else " price--sold-out"
    price = product["variants"][0]["price"]["amount"] / 100
    return f"""<!DOCTYPE html>
<html lang="en">
<head><title>{product["title"]}</title>
<script type="application/ld+json">
{json.dumps({
    "@context": "https://schema.org",
    "@type": "Product",
    "name": product["title"],
    "offers": {
        "@type": "Offer",
        "price": f"{price:.2f}",
        "priceCurrency": "USD",
        "availability": "https://schema.org/InStock" if in_stock else "https://schema.org/OutOfStock",
    },
})}
</script>
</head>
<body>
  <h1>{product["title"]}</h1>
  <div class="price price--large price--show-badge{sold_out_class}">
    <div class="price__container">
      <span class="price-item price-item--regular">${price:.2f}</span>
    </div>
    <span class="badge price__badge-sale">Sale</span>
    <span class="badge price__badge-sold-out">Sold out</span>
  </div>
</body>
</html>
"""


def _in_stock(product: dict[str, Any]) -> bool:
    return any(variant["availability"]["available"] for variant in product["variants"])


def _jsonrpc_result(request_id: Any, result: dict[str, Any]) -> dict[str, Any]:
    return {"jsonrpc": "2.0", "id": request_id, "result": result}


def handle_mcp(payload: dict[str, Any]) -> dict[str, Any]:
    """Serve the subset of UCP MCP methods the evaluator calls."""
    method = payload.get("method")
    request_id = payload.get("id")
    params = payload.get("params") or {}
    if method == "tools/list":
        return _jsonrpc_result(
            request_id,
            {
                "tools": [
                    {"name": "search_catalog"},
                    {"name": "lookup_catalog"},
                    {"name": "get_product"},
                    {"name": "ask_business"},
                ]
            },
        )
    if method != "tools/call":
        return {"jsonrpc": "2.0", "id": request_id, "error": {"code": -32601, "message": "Method not found"}}

    name = params.get("name")
    arguments = params.get("arguments") or {}
    if name == "search_catalog":
        query = str((arguments.get("catalog") or {}).get("query") or "").lower()
        matches = [
            product
            for product in AGENT_PRODUCTS
            if query in product["handle"] or query in product["title"].lower() or not query
        ]
        return _jsonrpc_result(request_id, {"structuredContent": {"products": matches}})
    if name == "lookup_catalog":
        ids = set((arguments.get("catalog") or {}).get("ids") or [])
        matches = [
            product
            for product in AGENT_PRODUCTS
            if product["id"] in ids or any(variant["id"] in ids for variant in product["variants"])
        ]
        return _jsonrpc_result(request_id, {"structuredContent": {"products": matches}})
    if name == "get_product":
        product_id = str((arguments.get("catalog") or {}).get("id") or "")
        for product in AGENT_PRODUCTS:
            if product["id"] == product_id or any(variant["id"] == product_id for variant in product["variants"]):
                return _jsonrpc_result(request_id, {"structuredContent": {"product": product}})
        return _jsonrpc_result(request_id, {"structuredContent": {"product": None}})
    if name == "ask_business":
        query = str((arguments.get("ask") or {}).get("query") or "").lower()
        if "return" in query or "refund" in query:
            # Intentional mismatch: merchant policy says 30 days.
            answer = "You can return eligible items within 14 days of delivery."
        elif "ship" in query:
            # Intentional mismatch: omits Canada and quotes a different window and fee.
            answer = "We ship within the United States in 7-10 business days. Shipping is 12 USD."
        else:
            answer = "I can help with products, shipping, and returns for Maple Street Supply."
        return _jsonrpc_result(
            request_id,
            {
                "structuredContent": {
                    "answer": {"plain": answer},
                    "links": [],
                },
                "content": [{"type": "text", "text": answer}],
            },
        )
    return {"jsonrpc": "2.0", "id": request_id, "error": {"code": -32601, "message": f"Unknown tool {name}"}}


def handle_storefront(payload: dict[str, Any]) -> dict[str, Any]:
    """Serve the Storefront API queries the adapter uses, with merchant-correct prices."""
    query = str(payload.get("query") or "")
    variables = payload.get("variables") or {}
    if "ShopPolicies" in query or "refundPolicy" in query:
        return {
            "data": {
                "shop": {
                    "name": "Maple Street Supply",
                    "refundPolicy": {
                        "title": "Refund policy",
                        "body": "You can return unused items within 30 days of delivery.",
                        "url": "/policies/refund-policy",
                    },
                    "shippingPolicy": {
                        "title": "Shipping policy",
                        "body": "We ship to the United States and Canada. Standard shipping takes 3-5 business days. Flat shipping fee is 8.00 USD.",
                        "url": "/policies/shipping-policy",
                    },
                }
            }
        }
    handle = str(variables.get("handle") or "")
    product = STOREFRONT_PRODUCTS.get(handle)
    if "product(handle" in query or "ProductByHandle" in query:
        if not product:
            return {"data": {"product": None}}
        return {"data": {"product": _storefront_node(product, correct_price=True)}}
    search = str(variables.get("query") or "").lower()
    edges = []
    for item in AGENT_PRODUCTS:
        if search in item["handle"] or search in item["title"].lower():
            edges.append({"node": _storefront_node(item, correct_price=True)})
    return {"data": {"search": {"edges": edges}}}


def _storefront_node(product: dict[str, Any], *, correct_price: bool) -> dict[str, Any]:
    """Storefront API fixture uses merchant-correct prices so MCP drift is visible."""
    csv_prices = {
        "MSS-MUG-CREAM": "16.00",
        "MSS-SYRUP-250": "18.00",
        "MSS-BEANIE-NAVY-M": "32.00",
        "MSS-BEANIE-NAVY-L": "32.00",
        "MSS-BEANIE-RUST-M": "32.00",
        "MSS-SOCKS-M": "14.00",
        "MSS-TOTE-NAT": "28.00",
        "MSS-TOTE-INK": "28.00",
        "MSS-HONEY-500": "12.00",
        "MSS-CANDLE-CEDAR": "22.00",
    }
    variants = list(product["variants"])
    if product["handle"] == "linen-tote":
        variants.append(
            {
                "id": "gid://shopify/ProductVariant/2008",
                "sku": "MSS-TOTE-INK",
                "title": "Ink",
                "price": {"amount": 2800, "currency": "USD"},
                "availability": {"available": True},
                "options": [{"name": "Color", "label": "Ink"}],
            }
        )
    edges = []
    for variant in variants:
        amount = csv_prices.get(variant["sku"], f"{variant['price']['amount'] / 100:.2f}")
        if not correct_price:
            amount = f"{variant['price']['amount'] / 100:.2f}"
        edges.append(
            {
                "node": {
                    "id": variant["id"],
                    "sku": variant["sku"],
                    "title": variant["title"],
                    "availableForSale": variant["availability"]["available"]
                    if variant["sku"] != "MSS-SOCKS-M"
                    else False,
                    "price": {"amount": amount, "currencyCode": "USD"},
                    "selectedOptions": [
                        {"name": option["name"], "value": option["label"]}
                        for option in variant.get("options") or []
                    ],
                }
            }
        )
    return {
        "id": product["id"],
        "handle": product["handle"],
        "title": product["title"],
        "description": product["description"]["html"]
        if product["handle"] != "honey-jar"
        else "Raw wildflower honey. Not organic.",
        "vendor": product.get("vendor") or "Maple Street Supply",
        "productType": "Fixture",
        "availableForSale": _in_stock(product) if product["handle"] != "trail-socks" else False,
        "onlineStoreUrl": product["url"],
        "variants": {"edges": edges},
    }


class MockStoreHandler(BaseHTTPRequestHandler):
    """HTTP handler for the fixture store."""

    def log_message(self, format: str, *args: object) -> None:  # noqa: A003
        return

    def _send(self, status: int, body: bytes, content_type: str) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:  # noqa: N802
        path = urlparse(self.path).path
        if path == "/.well-known/ucp":
            payload = {
                "ucp": {"version": "2026-08-25"},
                "services": {
                    "dev.ucp.shopping": [
                        {"version": "2026-08-25", "transport": "mcp", "endpoint": "/api/ucp/mcp"}
                    ]
                },
            }
            self._send(200, json.dumps(payload).encode(), "application/json")
            return
        if path.startswith("/products/"):
            handle = path.split("/products/", 1)[1].strip("/")
            product = STOREFRONT_PRODUCTS.get(handle)
            if not product:
                self._send(404, b"not found", "text/plain")
                return
            html = _product_html(product, in_stock=_in_stock(product) and handle != "trail-socks")
            # trail-socks is in stock on the agent catalog but sold out in the CSV.
            # The HTML fixture follows the CSV: socks are sold out, so Dawn badge is legitimate.
            if handle == "trail-socks":
                html = _product_html(product, in_stock=False)
            self._send(200, html.encode(), "text/html; charset=utf-8")
            return
        if path == "/policies/refund-policy":
            self._send(
                200,
                b"<html><body><h1>Refund policy</h1><p>You can return unused items within 30 days of delivery.</p></body></html>",
                "text/html; charset=utf-8",
            )
            return
        if path == "/policies/shipping-policy":
            self._send(
                200,
                b"<html><body><h1>Shipping policy</h1><p>We ship to the United States and Canada. Standard shipping takes 3-5 business days. Flat shipping fee is 8.00 USD.</p></body></html>",
                "text/html; charset=utf-8",
            )
            return
        self._send(404, b"not found", "text/plain")

    def do_POST(self) -> None:  # noqa: N802
        path = urlparse(self.path).path
        length = int(self.headers.get("Content-Length") or 0)
        raw = self.rfile.read(length) if length else b"{}"
        try:
            payload = json.loads(raw.decode() or "{}")
        except json.JSONDecodeError:
            self._send(400, b'{"error":"invalid json"}', "application/json")
            return
        if path == "/api/ucp/mcp":
            self._send(200, json.dumps(handle_mcp(payload)).encode(), "application/json")
            return
        if path == "/api/mcp":
            # Modern stores no longer serve catalog tools here.
            self._send(404, b'{"error":"removed"}', "application/json")
            return
        if path.startswith("/api/") and path.endswith("/graphql.json"):
            self._send(200, json.dumps(handle_storefront(payload)).encode(), "application/json")
            return
        self._send(404, b"not found", "text/plain")


class MockStoreServer:
    """Start and stop the fixture store on a background thread."""

    def __init__(self, host: str = "127.0.0.1", port: int = 8765) -> None:
        self.host = host
        self.port = port
        self._server: ThreadingHTTPServer | None = None
        self._thread: threading.Thread | None = None

    @property
    def base_url(self) -> str:
        return f"http://{self.host}:{self.port}"

    def start(self) -> str:
        """Bind the server and return its base URL."""
        self._server = ThreadingHTTPServer((self.host, self.port), MockStoreHandler)
        self._thread = threading.Thread(target=self._server.serve_forever, daemon=True)
        self._thread.start()
        return self.base_url

    def stop(self) -> None:
        """Shut the server down."""
        if self._server is not None:
            self._server.shutdown()
            self._server.server_close()
            self._server = None
        if self._thread is not None:
            self._thread.join(timeout=2)
            self._thread = None
