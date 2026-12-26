# Getting started

This guide walks a maintainer through setup, the offline demo, a consented store run, the report, a new check, and the tests. It assumes a local Python install and no Shopify credentials for the first run.

## 1. Setup

```bash
cd agentshop-eval
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
```

Confirm the CLI:

```bash
agentshop-eval --version
```

## 2. Run the offline demo

```bash
agentshop-eval demo
```

This starts the Maple Street Supply mock store on `127.0.0.1:8765`, evaluates it, and writes `examples/sample-report/`. No real store is contacted. The consent flag is not required.

You can also run the same path explicitly:

```bash
agentshop-eval run --config examples/offline.yaml
```

## 3. Read the report

Open `examples/sample-report/report.html`.

- The overall score is the average of category scores.
- Category scores show where the store is weak.
- Each mismatch lists expected value, observed value, likely cause, and fix.

The fixture is built to fail on purpose:

- Ceramic Mug price differs on Catalog MCP.
- Trail Socks are sold out in the CSV but available on Catalog MCP.
- Linen Tote is missing the Ink variant on Catalog MCP.
- Honey Jar description drifted.
- Ask MCP says 14-day returns; the policy says 30.
- Ask MCP shipping answer omits Canada and quotes the wrong window and fee.
- In-stock products include Dawn's hidden Sold out badge.

## 4. Point it at your Shopify dev store

Only do this for a store you own or that explicitly consented.

1. In Shopify Admin, export products to CSV.
2. Copy `examples/live.example.yaml` to `store.yaml`.
3. Set `store.domain` and `store.base_url` to your store.
4. Set `ground_truth.products_csv` to the export.
5. Put refund and shipping text in a policies YAML, or leave policies empty and let the run fetch public policy pages.
6. If you want Storefront API reads, create a Storefront token and export it:

```bash
export SHOPIFY_STOREFRONT_TOKEN=your-token
```

7. Run:

```bash
agentshop-eval run --config store.yaml --i-own-or-have-consent
```

The default live surfaces are UCP MCP at `/api/ucp/mcp` and, if enabled, the Storefront API. The tool uses Shopify's documented example agent profiles unless you host your own and set `catalog_profile` and `ask_profile`.

If Ask MCP is not available on the store, policy checks fail or skip with a note. Catalog checks can still run.

## 5. Add a new check

Example: flag products whose agent title is empty.

1. Add `src/agentshop_eval/checks/empty_title.py`:

```python
from agentshop_eval.models import Finding, GroundTruth, ObservedProduct

def check_empty_title(truth: GroundTruth, observed: dict[str, ObservedProduct]) -> list[Finding]:
    findings = []
    for product in truth.products:
        agent = observed.get(product.handle)
        if agent and not agent.title.strip():
            findings.append(Finding(
                check_id="facts.empty_title",
                category="facts",
                severity="medium",
                status="fail",
                subject=product.handle,
                expected=product.title,
                observed="(empty title)",
                likely_cause="The agent surface returned a product with no title.",
                fix="Set the product title in Admin and re-run.",
            ))
    return findings
```

2. Add `empty_title: bool = True` to `CheckConfig`.
3. Call the function from `checks/registry.py`.
4. Add a unit test with a hand-built observation.

## 6. Run tests

```bash
pytest
```

The suite covers money conversion, CSV loading, each comparison check, the consent gate, scoring, and a full offline run.

## 7. Optional LLM judge

Leave `judge.enabled` false unless you want a second opinion on free-text policy answers.

```bash
export OPENAI_API_KEY=your-key
```

Then set `judge.enabled: true`. The judge uses an OpenAI-compatible `/chat/completions` endpoint. Deterministic checks still run first.

## Limits

- This does not measure what the ChatGPT app shows a logged-in shopper.
- Live Shopify payloads were not exercised against a real store in the environment that built this kit. Use your own dev store for that.
- Multi-location inventory may need an inventory export beyond the product CSV.
