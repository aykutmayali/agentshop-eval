# AgentShop Eval report: Maple Street Supply

- Mode: `offline`
- Overall score: **60.2**
- Ground truth: fixture-store/products.csv; fixture-store/policies.yaml
- Surfaces: ucp_mcp, storefront_api, public_pages, legacy_mcp_probe
- Started: 2026-12-26T16:54:06.939658+00:00
- Finished: 2026-12-26T16:54:07.031244+00:00
- LLM judge: off

## Category scores

| Category | Score | Pass | Fail | Warn | Skip |
| --- | ---: | ---: | ---: | ---: | ---: |
| price | 80.0 | 8 | 2 | 0 | 0 |
| availability | 80.0 | 8 | 2 | 0 | 0 |
| variants | 90.0 | 9 | 1 | 0 | 0 |
| policies | 0.0 | 0 | 4 | 0 | 0 |
| facts | 92.9 | 13 | 1 | 0 | 0 |
| theme_html | 28.6 | 2 | 5 | 0 | 0 |
| protocol | 50.0 | 1 | 0 | 1 | 0 |

## Findings

### FAIL: ceramic-mug / MSS-MUG-CREAM

- Check: `price.mismatch` (price, high)
- Expected: 16.00 USD
- Observed: 14.00 USD
- Likely cause: Catalog MCP or the Storefront API is serving a stale or market-specific price that differs from the merchant export.
- Fix: Compare the variant price in Admin with the Catalog MCP `get_product` response. Republish the product if the channel price is stale.

### FAIL: linen-tote / MSS-TOTE-INK

- Check: `price.variant_missing` (price, high)
- Expected: 28.00 USD
- Observed: No matching agent variant with a price.
- Likely cause: The agent surface omitted this variant, or SKU and options did not line up with the export.
- Fix: Check that the variant is published and that its SKU and option values match the product CSV.

### FAIL: trail-socks / MSS-SOCKS-M

- Check: `availability.mismatch` (availability, high)
- Expected: unavailable
- Observed: available
- Likely cause: Inventory on the agent surface disagrees with the merchant export. Common causes: a stale catalog cache, a multi-location quantity the CSV did not include, or a continue-selling policy the agent ignored.
- Fix: Check Admin inventory for this SKU, including other locations. If the CSV is single-location only, re-export inventory and re-run. If Admin and the CSV agree, the agent surface is stale or wrong.

### FAIL: linen-tote / MSS-TOTE-INK

- Check: `availability.unknown` (availability, medium)
- Expected: available
- Observed: Agent surface did not report availability for this variant.
- Likely cause: The matching variant was missing, or the payload omitted `availability.available`.
- Fix: Inspect the Catalog MCP variant payload and the Storefront API `availableForSale` field.

### FAIL: linen-tote / MSS-TOTE-INK

- Check: `variants.missing` (variants, high)
- Expected: Color=Ink
- Observed: Variant not present on the agent surface.
- Likely cause: The variant is unpublished, filtered as unavailable, or identified by a different SKU.
- Fix: Confirm the variant is active. If Catalog MCP hides unavailable items by default, re-query with the storefront extension filter `available: false` if your profile negotiates it.

### FAIL: honey-jar

- Check: `facts.description_drift` (facts, medium)
- Expected: Raw wildflower honey. Not organic.
- Observed: Imported clover honey blend from overseas farms.
- Likely cause: The agent surface description is missing facts that the merchant export still contains.
- Fix: Compare the Online Store description with the Catalog MCP product description. Republish if the channel copy is stale.

### FAIL: refund window

- Check: `policies.refund_days_mismatch` (policies, high)
- Expected: 30 days
- Observed: You can return eligible items within 14 days of delivery.
- Likely cause: Ask MCP quoted a different return window than the merchant refund policy. The knowledge base may be stale or unpublished.
- Fix: Update the refund policy and the Agentic knowledge base so both state the same return window, then re-run.

### FAIL: shipping countries

- Check: `policies.shipping_country_mismatch` (policies, high)
- Expected: US, CA
- Observed: We ship within the United States in 7-10 business days. Shipping is 12 USD.
- Likely cause: Ask MCP omitted a country the merchant ships to, or failed to say that shipping is domestic only.
- Fix: Align the shipping policy and knowledge base with the countries you actually serve.

### FAIL: shipping window

- Check: `policies.shipping_window_mismatch` (policies, medium)
- Expected: 3-5 days
- Observed: We ship within the United States in 7-10 business days. Shipping is 12 USD.
- Likely cause: Ask MCP quoted a different delivery window than the shipping policy.
- Fix: Update the shipping policy and knowledge base to the same delivery window.

### FAIL: shipping fee

- Check: `policies.shipping_fee_mismatch` (policies, medium)
- Expected: 8.00 USD
- Observed: We ship within the United States in 7-10 business days. Shipping is 12 USD.
- Likely cause: Ask MCP quoted a different shipping fee than the merchant policy.
- Fix: Publish the current flat shipping fee in the policy and knowledge base.

### FAIL: maple-syrup-250ml

- Check: `dawn.hidden_sold_out` (theme_html, high)
- Expected: In-stock product HTML should not advertise Sold out.
- Observed: Hidden Dawn badge text: 'Sold out'; price wrapper sold-out class: False
- Likely cause: Dawn and Dawn-based themes print the Sold out badge in HTML on every product page and hide it with CSS unless the product is unavailable.
- Fix: In snippets/price.liquid, render the sold-out badge only when the product or selected variant is actually unavailable. Re-test variant switching after the change.

### FAIL: wool-beanie

- Check: `dawn.hidden_sold_out` (theme_html, high)
- Expected: In-stock product HTML should not advertise Sold out.
- Observed: Hidden Dawn badge text: 'Sold out'; price wrapper sold-out class: False
- Likely cause: Dawn and Dawn-based themes print the Sold out badge in HTML on every product page and hide it with CSS unless the product is unavailable.
- Fix: In snippets/price.liquid, render the sold-out badge only when the product or selected variant is actually unavailable. Re-test variant switching after the change.

### FAIL: ceramic-mug

- Check: `dawn.hidden_sold_out` (theme_html, high)
- Expected: In-stock product HTML should not advertise Sold out.
- Observed: Hidden Dawn badge text: 'Sold out'; price wrapper sold-out class: False
- Likely cause: Dawn and Dawn-based themes print the Sold out badge in HTML on every product page and hide it with CSS unless the product is unavailable.
- Fix: In snippets/price.liquid, render the sold-out badge only when the product or selected variant is actually unavailable. Re-test variant switching after the change.

### FAIL: linen-tote

- Check: `dawn.hidden_sold_out` (theme_html, high)
- Expected: In-stock product HTML should not advertise Sold out.
- Observed: Hidden Dawn badge text: 'Sold out'; price wrapper sold-out class: False
- Likely cause: Dawn and Dawn-based themes print the Sold out badge in HTML on every product page and hide it with CSS unless the product is unavailable.
- Fix: In snippets/price.liquid, render the sold-out badge only when the product or selected variant is actually unavailable. Re-test variant switching after the change.

### FAIL: honey-jar

- Check: `dawn.hidden_sold_out` (theme_html, high)
- Expected: In-stock product HTML should not advertise Sold out.
- Observed: Hidden Dawn badge text: 'Sold out'; price wrapper sold-out class: False
- Likely cause: Dawn and Dawn-based themes print the Sold out badge in HTML on every product page and hide it with CSS unless the product is unavailable.
- Fix: In snippets/price.liquid, render the sold-out badge only when the product or selected variant is actually unavailable. Re-test variant switching after the change.

### WARN: ceramic-mug / MSS-MUG-CREAM

- Check: `protocol.mcp_storefront_price_drift` (protocol, medium)
- Expected: 16.00 USD
- Observed: 14.00 USD
- Likely cause: Catalog MCP and the Storefront API returned different prices for the same SKU.
- Fix: Treat the merchant export as ground truth and inspect both official surfaces for stale channel data.


## Notes

- This tool does not query the ChatGPT, Gemini, Copilot, or other consumer AI apps.
- Independent tool, not affiliated with Shopify or OpenAI.
- Offline mode used the local mock store at http://127.0.0.1:8765.
- Read UCP profile version 2026-08-25.
- UCP MCP tools: search_catalog, lookup_catalog, get_product, ask_business
- Legacy /api/mcp probe: HTTP 404, tools=[].

---

Independent tool, not affiliated with Shopify or OpenAI.
