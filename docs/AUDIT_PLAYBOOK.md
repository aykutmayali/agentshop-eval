# AI Shopper Answer Audit playbook

Fixed price: **$199**. Consenting stores only. Up to **50 products**. Delivery in **5 business days**. The price includes **one re-run within 30 days**.

This is the delivery procedure for the paid audit that sits on top of AgentShop Eval. Do not scan a store that has not agreed in writing.

## Intake checklist

Collect these before any live request:

- Store URL and myshopify domain
- Merchant name and contact email
- Written consent, using the template below
- Product CSV export from Shopify Admin
- Refund policy text or confirmation that `/policies/refund-policy` is public
- Shipping policy text or confirmation that `/policies/shipping-policy` is public
- Store currency
- Whether a Storefront API token will be provided
- Theme name, if known, especially Dawn or a Dawn derivative
- Any products the merchant cares about most
- Product count. This audit covers up to 50 products.

Refuse the job if consent is missing, the store is not theirs, or they ask you to query ChatGPT or another consumer app.

## Consent wording template

> I confirm that I own `{store URL}` or that I am authorized to approve testing of it. I give Aykut Mayali permission to read the store's public product pages, policy pages, Storefront Catalog MCP / Ask MCP responses, and, if I provide a token, Storefront API product and policy data, for the sole purpose of an AI Shopper Answer Audit. I understand the audit does not place orders, does not query consumer AI apps such as ChatGPT, and does not change store data. I can withdraw consent by email before the run starts.

Record the date, name, and store URL with the signed reply.

## Run procedure

1. Save the consent record with the job folder.
2. Create a working directory for the store.
3. Place the CSV and policies YAML in that directory.
4. Copy `examples/live.example.yaml` to `store.yaml` and fill in the store fields.
5. Set `consent.i_own_or_have_consent: true` only after the consent record exists.
6. Run:

```bash
agentshop-eval run --config store.yaml --i-own-or-have-consent
```

7. Read `report.html` and `report.md`.
8. Spot-check every high-severity finding against Admin and the live product page.
9. Remove any finding that is a CSV export limitation, such as multi-location stock the product CSV cannot show. Note that limitation in the report.
10. Send the merchant the HTML report and a short fix list within 5 business days of a complete intake.
11. Offer one re-run within 30 days after they apply fixes. The $199 price includes that re-run.

Do not complete checkout. Do not create carts unless a later version of this playbook adds a read-only cart check and the merchant agrees.

## Report template

Use the generated HTML report as the body. Add a one-page cover note:

```text
AI Shopper Answer Audit
Store: {name}
Date: {date}
Overall score: {score}

What this measures
Whether Shopify's official agent surface returns the same price, stock,
variants, product facts, and policy facts as your own export and policies.

What this does not measure
What the ChatGPT, Gemini, or Copilot apps show a particular shopper.

Top fixes
1. {fix}
2. {fix}
3. {fix}

Category scores
{paste category table}

Next step
Apply the fixes, then reply within 30 days to schedule the included re-run.
```

## 30-minute walkthrough agenda

1. **3 min.** Restate the question: do official agent answers match the store's own data?
2. **5 min.** Show the scorecard and explain category scores.
3. **10 min.** Walk the high-severity mismatches: price, stock, variants, policies, Dawn HTML.
4. **5 min.** Show one product page source if the Dawn Sold out badge is present.
5. **5 min.** Agree the fix order and the re-run date.
6. **2 min.** Confirm what will not be done: no consumer-app scraping, no checkout, no unpublished Admin changes by the auditor.

## After the job

- Keep the consent record, CSV, config, and reports together.
- Do not publish a merchant's report without permission.
- The public sample report must stay the fixture store, never a client store.
