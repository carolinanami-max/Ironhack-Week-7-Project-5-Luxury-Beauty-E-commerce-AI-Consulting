"""
data/raw/generate_dataset.py
Maison Beauté — Luxury Beauty E-Commerce
Generates synthetic operational data for the project.
Run this first before any other script.

Usage:
    python data/raw/generate_dataset.py
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import random
import json
import os

random.seed(42)
np.random.seed(42)

START_DATE  = datetime(2025, 1, 1)
N_CUSTOMERS = 120
N_ORDERS    = 480

PRODUCTS = [
    {"id": "SKU-001", "name": "La Crème Lumière (50ml)",      "category": "Skincare",  "price": 285.00, "cost": 68.0},
    {"id": "SKU-002", "name": "Absolue Soft Cream (60ml)",    "category": "Skincare",  "price": 320.00, "cost": 80.0},
    {"id": "SKU-003", "name": "N°5 Eau de Parfum (100ml)",    "category": "Fragrance", "price": 195.00, "cost": 38.0},
    {"id": "SKU-004", "name": "Mon Paris EDP (90ml)",         "category": "Fragrance", "price": 145.00, "cost": 30.0},
    {"id": "SKU-005", "name": "Rouge Allure Velvet (3.5g)",   "category": "Makeup",    "price": 58.00,  "cost": 12.0},
    {"id": "SKU-006", "name": "Dior Forever Foundation",      "category": "Makeup",    "price": 72.00,  "cost": 15.0},
    {"id": "SKU-007", "name": "Kérastase Serum (50ml)",       "category": "Hair care", "price": 98.00,  "cost": 22.0},
    {"id": "SKU-008", "name": "Advanced Night Repair (30ml)", "category": "Skincare",  "price": 175.00, "cost": 42.0},
    {"id": "SKU-009", "name": "Rénergie Multi-Lift (50ml)",   "category": "Skincare",  "price": 155.00, "cost": 36.0},
    {"id": "SKU-010", "name": "Hypnôse Mascara (6ml)",        "category": "Makeup",    "price": 48.00,  "cost": 10.0},
    {"id": "SKU-011", "name": "Santal 33 EDP (100ml)",        "category": "Fragrance", "price": 225.00, "cost": 48.0},
    {"id": "SKU-012", "name": "Olaplex No.3 (100ml)",         "category": "Hair care", "price": 38.00,  "cost": 9.0},
]

CHANNELS   = ["organic_search", "instagram", "email", "referral", "tiktok", "direct"]
COUNTRIES  = ["DE", "DE", "DE", "DE", "AT", "CH", "NL", "FR"]
SKIN_TYPES = ["dry", "oily", "combination", "sensitive", "normal"]
AGE_GROUPS = ["18-24", "25-34", "35-44", "45-54", "55+"]


def generate_customers(n):
    rows = []
    for i in range(n):
        join_date = START_DATE + timedelta(days=random.randint(0, 300))
        rows.append({
            "customer_id":  f"CUST-{i+1:04d}",
            "join_date":    join_date.strftime("%Y-%m-%d"),
            "country":      random.choice(COUNTRIES),
            "age_group":    random.choice(AGE_GROUPS),
            "skin_type":    random.choice(SKIN_TYPES),
            "channel":      random.choice(CHANNELS),
            "email_optin":  random.choices([True, False], weights=[0.72, 0.28])[0],
            "ltv_eur":      0.0,
            "order_count":  0,
        })
    return pd.DataFrame(rows)


def generate_orders(customers_df, n):
    orders = []
    month_weights = [0.06, 0.06, 0.08, 0.08, 0.07, 0.06, 0.07, 0.07, 0.08, 0.09, 0.12, 0.16]

    for _ in range(n):
        customer  = customers_df.sample(1).iloc[0]
        month     = random.choices(range(1, 13), weights=month_weights)[0]
        day       = random.randint(1, 28)
        order_date = datetime(2025, month, day)
        n_items   = random.choices([1, 2, 3], weights=[0.65, 0.25, 0.10])[0]
        items     = random.sample(PRODUCTS, min(n_items, len(PRODUCTS)))
        subtotal  = sum(p["price"] for p in items)
        discount  = round(subtotal * random.choices([0, 0.1, 0.15, 0.2], weights=[0.65, 0.20, 0.10, 0.05])[0], 2)
        revenue   = round(subtotal - discount, 2)
        cogs      = round(sum(p["cost"] for p in items), 2)
        margin    = round(revenue - cogs, 2)

        orders.append({
            "order_id":      f"ORD-{len(orders)+1:05d}",
            "customer_id":   customer["customer_id"],
            "order_date":    order_date.strftime("%Y-%m-%d"),
            "month":         month,
            "quarter":       f"Q{(month-1)//3+1}",
            "channel":       customer["channel"],
            "country":       customer["country"],
            "product_ids":   "|".join(p["id"] for p in items),
            "categories":    "|".join(set(p["category"] for p in items)),
            "n_items":       n_items,
            "subtotal_eur":  round(subtotal, 2),
            "discount_eur":  discount,
            "revenue_eur":   revenue,
            "cogs_eur":      cogs,
            "margin_eur":    margin,
            "margin_pct":    round((margin / revenue) * 100, 1) if revenue > 0 else 0,
            "returned":      random.choices([False, True], weights=[0.88, 0.12])[0],
        })

    df = pd.DataFrame(orders)
    ltv = df.groupby("customer_id")["revenue_eur"].sum()
    cnt = df.groupby("customer_id")["order_id"].count()
    customers_df["ltv_eur"]     = customers_df["customer_id"].map(ltv).fillna(0).round(2)
    customers_df["order_count"] = customers_df["customer_id"].map(cnt).fillna(0).astype(int)
    return df


def generate_chatbot_logs(n=200):
    intents = ["product recommendation", "ingredient question", "shade matching",
               "order status", "return request", "skin concern advice", "gifting help", "discount inquiry"]
    rows = []
    for i in range(n):
        intent   = random.choice(intents)
        resolved = random.choices([True, False], weights=[0.82, 0.18])[0]
        date     = START_DATE + timedelta(days=random.randint(0, 364))
        rows.append({
            "session_id":       f"SESS-{i+1:05d}",
            "date":             date.strftime("%Y-%m-%d"),
            "intent":           intent,
            "resolved":         resolved,
            "escalated_human":  not resolved and random.random() < 0.6,
            "latency_ms":       max(300, int(np.random.normal(1200, 350))),
            "confidence_score": round(random.uniform(0.62, 0.98), 3),
            "thumbs_up":        resolved and random.random() > 0.15,
            "model_version":    random.choices(["claude-haiku", "claude-sonnet"], weights=[0.7, 0.3])[0],
            "tokens_in":        random.randint(80, 400),
            "tokens_out":       random.randint(120, 600),
        })
    return pd.DataFrame(rows)


def generate_email_campaigns():
    campaigns = [
        ("Jan Welcome Series",       "Jan", "welcome"),
        ("Valentine's Day Gifting",  "Feb", "seasonal"),
        ("Spring Skincare Edit",     "Mar", "product"),
        ("Mother's Day Luxury",      "May", "seasonal"),
        ("Summer Refresh",           "Jun", "product"),
        ("Back to Routine",          "Sep", "product"),
        ("Golden Hour Anti-aging",   "Oct", "educational"),
        ("Black Friday Preview",     "Nov", "promotional"),
        ("Holiday Gifting Guide",    "Dec", "seasonal"),
        ("New Year New Ritual",      "Dec", "product"),
    ]
    rows = []
    for name, month_str, ctype in campaigns:
        sent      = random.randint(800, 3200)
        open_rate = round(random.uniform(0.28, 0.52), 3)
        ctr       = round(open_rate * random.uniform(0.18, 0.35), 3)
        conv      = round(ctr * random.uniform(0.08, 0.22), 4)
        rows.append({
            "campaign_name":  name,
            "month":          month_str,
            "type":           ctype,
            "sent":           sent,
            "opens":          int(sent * open_rate),
            "open_rate_pct":  round(open_rate * 100, 1),
            "clicks":         int(sent * ctr),
            "ctr_pct":        round(ctr * 100, 1),
            "conversions":    int(sent * conv),
            "conv_rate_pct":  round(conv * 100, 2),
            "revenue_eur":    round(int(sent * conv) * random.uniform(145, 285), 2),
            "unsubscribes":   int(sent * random.uniform(0.002, 0.008)),
        })
    return pd.DataFrame(rows)


if __name__ == "__main__":
    base = "data"

    print("Generating customers...")
    customers_df = generate_customers(N_CUSTOMERS)

    print("Generating orders...")
    orders_df = generate_orders(customers_df, N_ORDERS)

    print("Generating chatbot logs...")
    chatbot_df = generate_chatbot_logs(200)

    print("Generating email campaigns...")
    email_df = generate_email_campaigns()

    products_df = pd.DataFrame(PRODUCTS)
    products_df["margin_pct"] = ((products_df["price"] - products_df["cost"]) / products_df["price"] * 100).round(1)

    # Save raw
    customers_df.to_csv(f"{base}/raw/customers.csv",         index=False)
    orders_df.to_csv(f"{base}/raw/orders.csv",               index=False)
    chatbot_df.to_csv(f"{base}/raw/chatbot_logs.csv",        index=False)
    email_df.to_csv(f"{base}/raw/email_campaigns.csv",       index=False)
    products_df.to_csv(f"{base}/raw/products.csv",           index=False)

    # Monthly summary
    monthly = orders_df.groupby("month").agg(
        orders=("order_id", "count"),
        revenue_eur=("revenue_eur", "sum"),
        avg_order_value=("revenue_eur", "mean"),
        total_margin=("margin_eur", "sum"),
        returns=("returned", "sum"),
    ).reset_index()
    monthly["avg_order_value"] = monthly["avg_order_value"].round(2)
    monthly["total_margin"]    = monthly["total_margin"].round(2)
    monthly["return_rate_pct"] = (monthly["returns"] / monthly["orders"] * 100).round(1)
    monthly.to_csv(f"{base}/processed/monthly_summary.csv", index=False)

    # Category summary
    orders_df["category"] = orders_df["categories"].str.split("|")
    cat_exp = orders_df.explode("category")
    cat_summary = cat_exp.groupby("category").agg(
        orders=("order_id", "count"),
        revenue=("revenue_eur", "sum"),
    ).reset_index()
    cat_summary["revenue_share_pct"] = (cat_summary["revenue"] / cat_summary["revenue"].sum() * 100).round(1)
    cat_summary.to_csv(f"{base}/processed/category_summary.csv", index=False)

    # Summary stats JSON
    total_rev   = orders_df["revenue_eur"].sum()
    repeat_cust = (customers_df["order_count"] > 1).sum()
    summary = {
        "total_revenue_eur":       round(total_rev, 2),
        "total_orders":            len(orders_df),
        "avg_order_value_eur":     round(orders_df["revenue_eur"].mean(), 2),
        "total_customers":         len(customers_df),
        "repeat_customers":        int(repeat_cust),
        "repeat_rate_pct":         round(repeat_cust / len(customers_df) * 100, 1),
        "overall_return_rate_pct": round(orders_df["returned"].mean() * 100, 1),
        "chatbot_resolution_rate": round(chatbot_df["resolved"].mean() * 100, 1),
        "chatbot_sessions":        len(chatbot_df),
        "email_campaigns":         len(email_df),
    }
    with open(f"{base}/processed/summary_stats.json", "w") as f:
        json.dump(summary, f, indent=2)

    print(f"\n✅ Dataset generation complete.")
    print(f"   Customers : {len(customers_df)}")
    print(f"   Orders    : {len(orders_df)}")
    print(f"   Revenue   : €{total_rev:,.2f}")
    print(f"   Chatbot   : {len(chatbot_df)} sessions")
    print(f"   Emails    : {len(email_df)} campaigns")
