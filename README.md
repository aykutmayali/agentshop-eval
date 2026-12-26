# AgentShop Eval

AgentShop Eval checks whether the answers an AI shopping agent can get from a Shopify store's official agent surface match the merchant's own product export and policies.

It compares price, availability, variants, shipping and return policy, and product facts. It also detects the Dawn theme problem where raw product HTML says **Sold out** while the product is in stock.

**Independent tool, not affiliated with Shopify or OpenAI.**

This tool does **not** query the ChatGPT, Gemini, Copilot, or other consumer AI apps. It reads Shopify's documented agent and storefront surfaces, plus files the merchant already owns.

**Consent only.** Live requests stay blocked until you pass `--i-own-or-have-consent` or set `consent.i_own_or_have_consent: true`. Test only stores you own or that explicitly consented. The offline demo does not need that flag.

Project page: [https://aykutmayali.com/agentshop-eval/](https://aykutmayali.com/agentshop-eval/)  
Done-for-you audit: [https://aykutmayali.gumroad.com/l/ai-shopper-answer-audit](https://aykutmayali.gumroad.com/l/ai-shopper-answer-audit)  
Contact: [hello@aykutmayali.com](mailto:hello@aykutmayali.com)

## Quick start

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
agentshop-eval demo
```

The demo starts a local mock store, runs every check, and writes:

- `examples/sample-report/report.html`
- `examples/sample-report/report.md`
- `examples/sample-report/report.json`

Open the HTML report in a browser. The fixture store, Maple Street Supply, contains intentional mismatches so you can see how failures are reported.

## Run against a store you own

Only test a store you own, or a store that explicitly consented.

1. Export products from Shopify Admin as CSV.
2. Copy `examples/live.example.yaml` and point it at that CSV and your policies.
3. Confirm ownership or consent, then run:

```bash
agentshop-eval run --config store.yaml --i-own-or-have-consent
```

Live requests stay blocked until that flag or `consent.i_own_or_have_consent: true` is set.

## What it reads

As of the Shopify developer docs read on 26 December 2026:

- Storefront Catalog MCP and Ask MCP at `https://{store}/api/ucp/mcp`
- Optional Storefront API at `https://{store}.myshopify.com/api/2026-10/graphql.json`
- Public product HTML, JSON-LD, and `/policies/*` pages
- A probe of the retired `/api/mcp` path, which Shopify says no longer serves catalog and cart tools

Where a live store's payload differs from the docs, the adapters isolate that surface so checks stay unchanged.

## Documentation

- [Getting started](docs/GETTING_STARTED.md)
- [Architecture](docs/ARCHITECTURE.md)
- [Glossary](docs/GLOSSARY.md)
- [Audit playbook](docs/AUDIT_PLAYBOOK.md)

## Sample report

The public sample report is generated from the fixture store, Maple Street Supply. The mismatches are intentional.

![Sample report scorecard for Maple Street Supply](examples/sample-report/report.png)

[examples/sample-report/report.html](examples/sample-report/report.html)

## Want a done-for-you audit?

**AI Shopper Answer Audit, $199.** Consenting stores only. Up to 50 products, delivery in 5 business days, and one re-run within 30 days.

- Project page: [https://aykutmayali.com/agentshop-eval/](https://aykutmayali.com/agentshop-eval/)
- Buy the audit: [https://aykutmayali.gumroad.com/l/ai-shopper-answer-audit](https://aykutmayali.gumroad.com/l/ai-shopper-answer-audit)
- Contact: [hello@aykutmayali.com](mailto:hello@aykutmayali.com)

## Tests

```bash
pytest
```

## License

MIT. See [LICENSE](LICENSE).
