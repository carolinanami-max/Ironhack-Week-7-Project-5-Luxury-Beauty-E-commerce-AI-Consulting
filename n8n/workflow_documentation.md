# n8n Workflow Documentation
## Maison Beauté — AI Email Personalisation Proof of Concept

### Overview
This workflow automates post-purchase email personalisation for Maison Beauté.
Every day at 9:00 AM it fetches yesterday's orders, classifies each by product
category and spend tier, calls Claude to write a personalised subject line and
opening paragraph, then dispatches the email via the connected ESP (Klaviyo or SendGrid).

**Linked use case:** UC2 — Personalised Email & CRM Automation  
**Status:** Proof of concept — ready to connect to live Shopify store

---

### Workflow Steps

| Step | Node | Purpose |
|------|------|---------|
| 1 | Daily Trigger | Fires every day at 09:00 |
| 2 | Fetch Orders (Shopify) | Pulls all orders from last 24 hours via Shopify API |
| 3 | Any orders? (IF) | Short-circuits the workflow on zero-order days |
| 4 | Split Orders | Creates one execution path per order |
| 5 | Classify Segment | JavaScript: detects product category (Skincare / Fragrance / Makeup / Hair care) and spend tier (starter / premium / luxury) |
| 6 | Generate AI Copy (Claude) | Calls Claude Haiku to write a personalised subject line + opening paragraph for each customer |
| 7 | Merge | Combines AI output with order metadata |
| 8 | Send Email | Dispatches via Klaviyo / SendGrid template with dynamic fields |
| 9 | Log | Console logs each send event; LangSmith traces the Claude call |

---

### How to import this workflow into n8n

1. Open n8n (cloud or self-hosted)
2. Click **Workflows → Import from File**
3. Select `workflow.json` from this folder
4. Set the required credentials (see below)
5. Activate the workflow

### Required credentials in n8n

| Credential | Where to get it |
|------------|----------------|
| `SHOPIFY_API_URL` | Shopify admin → Apps → Private apps |
| `SHOPIFY_ACCESS_TOKEN` | Same as above |
| Anthropic API key | console.anthropic.com |
| Klaviyo / SendGrid API key | Your ESP dashboard |

---

### Why this matters for Chleo

**Before this workflow:** Someone on the team manually writes post-purchase emails — or uses a generic template for everyone.

**After:** Each customer receives an email that references their exact purchase, written in Maison Beauté's voice by Claude. The whole process runs automatically overnight with no human input.

**Expected impact (based on industry benchmarks):**
- Open rate: 38–52% vs 20% industry average for generic sends
- Click-through rate: 8–14% vs 3–5% generic
- Estimated revenue uplift: +15–25% from repeat purchases triggered by personalised follow-ups

**Transparency:** Every Claude call is traced in LangSmith. You can review exactly what the AI wrote, for whom, and flag any off-brand outputs — all from one dashboard.
