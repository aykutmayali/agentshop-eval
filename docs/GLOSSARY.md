# Glossary

Plain-English definitions for terms used in this project.

**Adapter.** Code that talks to one store surface and converts its answers into the shared observation format used by checks.

**Agent profile.** A JSON file an AI agent publishes so a store can see which commerce capabilities the agent supports. Shopify UCP requests must include the profile URL.

**Agentic commerce.** Shopping in which an AI agent searches, compares, and sometimes buys on a person's behalf.

**Ask MCP.** Shopify's UCP tool `ask_business`. It answers questions about a store's products, policies, and services from the knowledge base and related store information.

**Availability.** Whether a product or variant can be sold right now. Catalog MCP uses `availability.available`. The Storefront API uses `availableForSale`. A CSV uses inventory quantity and selling policy.

**Catalog MCP.** See Storefront Catalog MCP.

**Check.** One comparison, such as "does this SKU's agent price match the CSV price?"

**Consent.** Written or explicit permission to test a store you do not own. This tool also treats store ownership as sufficient. Live runs refuse to start without it.

**Dawn.** Shopify's reference Online Store theme. Many themes copy its markup, including a Sold out badge that is printed in HTML and hidden with CSS.

**Eval.** A repeatable test of system answers against known correct answers.

**Finding.** One check result: pass, fail, warn, skip, or error, plus the expected value, observed value, likely cause, and fix.

**Fixture store.** The local Maple Street Supply mock used by the offline demo. It is not a real merchant.

**Ground truth.** The merchant's own correct data: product CSV or Admin export, plus refund and shipping policy text.

**Handle.** The URL slug of a product, such as `wool-beanie` in `/products/wool-beanie`.

**JSON-LD.** Structured product data embedded in a page as `application/ld+json`. Agents and crawlers sometimes read it for price and availability.

**LLM-as-judge.** An optional language model that grades a free-text answer against a policy. It is off by default.

**MCP (Model Context Protocol).** A protocol that lets an AI agent list and call tools on a server.

**Minor units.** The integer form of a price. For USD, 1899 means 18.99.

**Observed product.** What an agent surface returned for one product after normalization.

**Offline mode.** A run that uses the local mock store and fixtures. It needs no Shopify credentials and no consent flag.

**Policy.** Store rules such as returns and shipping. Ask MCP may paraphrase them. The evaluator compares the facts, not the wording.

**Scorecard.** Category scores and an overall average built from findings.

**SKU.** Stock keeping unit. The most reliable key for matching a CSV variant to an agent variant.

**Storefront API.** Shopify's GraphQL API for reading products, collections, and shop policies from a storefront.

**Storefront Catalog MCP.** Shopify's per-store MCP catalog. Current tools are `search_catalog`, `lookup_catalog`, and `get_product` on `/api/ucp/mcp`.

**Storefront MCP.** The older name for Shopify's per-store MCP catalog and cart tools. Shopify's migration guide says those tools were removed from `/api/mcp`.

**UCP (Universal Commerce Protocol).** An open protocol for agent shopping. Shopify implements catalog, Ask, cart, and checkout capabilities on top of it.

**Variant.** One buyable version of a product, such as Navy / Medium. Size and color are common variant options.
