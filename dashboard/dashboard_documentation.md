# Tableau Dashboard Documentation
## Maison Beauté — AI Readiness Dashboard

### Dashboard design principles applied
- **Communication layer** (not analysis layer): pre-digested KPIs for a non-technical CEO
- **Stakeholder-focused**: built for Chleo — answers "so what?" not "what is this?"
- **Single source of truth**: all sheets pull from the same joined data source
- **Action-oriented**: every view leads to a business decision

---

## Data connection — step by step (10 min)

### 1. Open Tableau Desktop (or Tableau Public)

### 2. Connect to your primary data source
- Click **"Text File"** → navigate to `data/raw/orders.csv` → Open

### 3. Add customers via join
In the data source canvas:
- Click **"Add"** → add `customers.csv`
- Join on `customer_id = customer_id` (Left Join)

### 4. Add additional data sources
- Data → New Data Source → Text File → `data/processed/monthly_summary.csv` → name it **"Monthly Summary"**
- Data → New Data Source → Text File → `data/raw/email_campaigns.csv` → name it **"Email Campaigns"**
- Data → New Data Source → Text File → `data/raw/chatbot_logs.csv` → name it **"Chatbot Logs"**

---

## Calculated fields to create

In the **Orders + Customers** data source:

| Field name | Formula |
|-----------|---------|
| `Margin %` | `SUM([Margin Eur]) / SUM([Revenue Eur])` |
| `Return Flag` | `IF [Returned] = "True" THEN 1 ELSE 0 END` |
| `Return Rate %` | `SUM([Return Flag]) / COUNT([Order Id])` |
| `Is Repeat Customer` | `IF [Order Count] > 1 THEN 1 ELSE 0 END` |
| `Repeat Rate %` | `SUM([Is Repeat Customer]) / COUNTD([Customer Id])` |

---

## Dashboard 1 — Executive Summary

### KPI cards (6 BANs across the top)
Create one sheet per KPI → arrange horizontally on the dashboard canvas.

| Sheet name | Metric | Format |
|-----------|--------|--------|
| `KPI - Revenue` | `SUM([Revenue Eur])` | €#,### |
| `KPI - Orders` | `COUNT([Order Id])` | # |
| `KPI - AOV` | `SUM([Revenue Eur]) / COUNT([Order Id])` | €### |
| `KPI - Customers` | `COUNTD([Customer Id])` | # |
| `KPI - Repeat Rate` | `[Repeat Rate %]` | #.#% |
| `KPI - Return Rate` | `[Return Rate %]` | #.#% |

For each: Mark type = **Text**, drag measure to Text, bold 28pt font.

### Monthly Revenue Trend (line chart)
- Source: Monthly Summary
- Columns: `Month` (discrete), Rows: `Revenue Eur` (continuous)
- Mark type: Line with circle markers
- Add average reference line (dashed, grey)
- Annotate December: "Holiday peak"

### Revenue by Category (pie or bar)
- Color: `Categories`, Angle/Size: `SUM([Revenue Eur])`
- Label each slice with category name + % of total

---

## Dashboard 2 — Channel & Customer Insights

### Revenue by Channel (horizontal bar)
- Rows: `Channel` sorted by SUM Revenue descending
- Columns: `SUM([Revenue Eur])`
- Add data labels

### Orders by Country (map)
- Double-click `Country` — Tableau auto-geocodes ISO-2 codes (DE, AT, CH, NL, FR)
- Color: `COUNT([Order Id])`, sequential blue palette
- Title: "Order Volume by Country"

### Customer LTV Distribution (histogram)
- Rows: `LTV Eur` → right-click → Create Bins (size: 50)
- Columns: `COUNT([Customer Id])`

### Top Customers Table
- Rows: Customer Id, Country, Age Group, LTV Eur, Order Count
- Sort by LTV descending, top 15 filter

---

## Dashboard 3 — AI Use Case Evidence

### Chatbot Resolution by Intent (bar)
- Source: Chatbot Logs
- Create: `Resolved Flag = IF [Resolved] = "True" THEN 1 ELSE 0 END`
- Rows: `Intent`, Columns: `AVG([Resolved Flag])` as %
- Reference line at 0.80 (target)
- Color: diverging green/red from 0.5

### Email Performance (dual axis)
- Source: Email Campaigns
- Columns: `Campaign Name`
- Left axis (bar): `Open Rate Pct`
- Right axis (line): `Conv Rate Pct`
- Reference line at 20% open rate = industry average

### Chatbot Confidence Over Time (line)
- Source: Chatbot Logs
- Columns: `Date` by month, Rows: `AVG([Confidence Score])`
- Reference line at 0.85 (acceptable threshold)

### Text box (on dashboard canvas):
> Every chatbot interaction and AI-generated email shown here is logged in LangSmith.
> Chleo can audit any AI decision — what it said, to whom, and why — at any time.

---

## Colour palette

| Colour | Hex | Use |
|--------|-----|-----|
| Brand purple | `#534AB7` | Primary bars, key lines |
| Teal | `#1D9E75` | Positive metrics |
| Amber | `#BA7517` | Warnings, secondary |
| Light grey | `#D3D1C7` | Backgrounds, reference lines |

Apply via: Format → Workbook Theme → Edit → Default Colour = `#534AB7`

---

## Export for submission

**Packaged workbook (includes all CSVs — submit this):**
File → Export Packaged Workbook → save as `dashboard/dashboard.twbx`

**Tableau Public (free, shareable URL):**
Server → Tableau Public → Save to Tableau Public → copy URL into README

---

## File naming

```
dashboard/
├── dashboard.twbx          ← packaged workbook
└── dashboard_documentation.md
```
