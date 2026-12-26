# Architecture

AgentShop Eval is a read-only evaluator. It loads merchant ground truth, asks a store's official surfaces the same questions a shopping agent would ask, compares the answers, and writes a scored report.

## Components

| Component | Role |
| --- | --- |
| CLI (`agentshop_eval.cli`) | Parses commands, loads config, prints the score. |
| Config (`agentshop_eval.config`) | YAML contract for store, files, surfaces, checks, and consent. |
| Consent gate (`agentshop_eval.consent`) | Blocks live HTTP until ownership or consent is confirmed. |
| Ground truth loaders | Read Shopify product CSV, optional Admin JSON, and policy YAML. |
| HTTP client | Shared fetcher with pause and `Retry-After` handling. |
| UCP MCP adapter | Calls `search_catalog`, `get_product`, `lookup_catalog`, and `ask_business` on `/api/ucp/mcp`. |
| Storefront API adapter | Optional GraphQL reader for products and shop policies. |
| Public pages adapter | Fetches product HTML, JSON-LD, and policy pages. |
| Legacy MCP probe | Records whether retired `/api/mcp` still answers. It does not call old catalog tools. |
| Checks | Deterministic comparisons for price, stock, variants, facts, policies, and Dawn HTML. |
| Judge | Optional OpenAI-compatible LLM judge for free-text policy answers. Off by default. |
| Scorer | Category scores plus one overall average. |
| Reporters | HTML, Markdown, and JSON. |
| Mock store | Local fixture server used by the demo and tests. |

## Data flow

```mermaid
flowchart TD
  config[YAML config] --> consent{Offline or consent?}
  consent -->|no| blocked[Stop before any live request]
  consent -->|yes| truth[Load CSV and policies]
  truth --> surfaces[Query agent surfaces]
  surfaces --> ucp[UCP MCP /api/ucp/mcp]
  surfaces --> api[Storefront API]
  surfaces --> pages[Product HTML and policies]
  surfaces --> legacy[Probe retired /api/mcp]
  ucp --> checks[Deterministic checks]
  api --> checks
  pages --> checks
  truth --> checks
  checks --> judge{LLM judge enabled?}
  judge -->|no| score[Category scores]
  judge -->|yes| llm[OpenAI-compatible judge]
  llm --> score
  score --> reports[HTML Markdown JSON]
```

## Run sequence

1. Load YAML.
2. If `mode` is `live`, require `--i-own-or-have-consent` or the matching config field.
3. If `mode` is `offline`, start the mock store.
4. Load ground truth from the merchant export.
5. Discover `/.well-known/ucp` and list MCP tools.
6. For each product handle, resolve the product on Catalog MCP, then call `get_product`.
7. Ask refund and shipping questions through `ask_business`.
8. Optionally read the same products from the Storefront API and note MCP/API drift.
9. Fetch product HTML for the Dawn check.
10. Run enabled checks.
11. Optionally run the LLM judge.
12. Score and write reports.

## Design decisions

**Deterministic first.** Price, stock, and option values are exact facts. Comparing them with string and integer equality is cheaper and more stable than asking a model. The LLM judge is reserved for free text and stays off unless configured.

**Handle-based matching.** Merchant CSVs identify products by URL handle. Catalog MCP `get_product` wants a GID. The UCP adapter searches by handle, then fetches the product. That keeps checks independent of Shopify IDs, which a CSV may not include.

**Minor-unit money.** Catalog MCP returns integer minor units. CSV and Storefront API return decimals. Everything is converted to minor units before comparison so `18.00` and `1800` are the same price.

**Category scores.** One overall number is useful for `--fail-under`, but a store can have perfect prices and a wrong refund window. The report always shows both.

**Consent before sockets.** The gate runs before the HTTP client is used for a live store. Offline mode is exempt because the mock server is local.

**No consumer UI automation.** The tool never drives ChatGPT or any other consumer app. Those answers are personalized and the consumer terms restrict automated extraction.

**No checkout.** Cart and Checkout MCP can change store state. This evaluator only reads catalog, Ask, Storefront API, and public pages.

## Extension points

### Add a check

1. Create `src/agentshop_eval/checks/your_check.py` with a function that returns `Finding` objects.
2. Add a flag to `CheckConfig`.
3. Call the function from `checks/registry.py`.
4. Add a unit test that builds ground truth and observations by hand.

### Add a platform adapter

Implement `AgentSurfaceAdapter`:

- `list_tools`
- `get_product`
- `search_products`
- optional `ask_policy`

Normalize the platform payload into `ObservedProduct`. Checks should not learn a new price shape.

### Replace the judge

Implement `Judge.judge_policy_answer` and construct it in the runner. Keep the default path judge-free.

## Shopify details that can change

These were verified on shopify.dev on 26 December 2026 and are isolated in adapters:

- Current catalog and Ask endpoint: `/api/ucp/mcp`
- Required agent profile URL on every UCP request
- Catalog MCP prices in minor units
- Storefront API version `2026-10`
- Retired `/api/mcp` catalog and cart tools

If Shopify changes a payload, update the adapter and its fixture. Do not spread protocol details into checks.

## Trade-offs

- Searching Catalog MCP by handle is slower than looking up a known GID, but CSVs often lack GIDs.
- The mock store is not a full Shopify implementation. It is enough to exercise the evaluator.
- Public `/products/{handle}` HTML is used for the Dawn check. That is theme markup, not an agent API.
- Tokenless Storefront API access is limited. A live store may need a Storefront token for some fields.
- The optional judge depends on a third-party model and can disagree with the deterministic extractors. The report keeps both results separate.
