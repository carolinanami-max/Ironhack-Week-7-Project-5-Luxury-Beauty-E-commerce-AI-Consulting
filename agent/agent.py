"""
agent/agent.py
Maison Beauté — Business Intelligence Agent

A LangChain agent with 7 data analysis tools that generates business insights
from the Maison Beauté dataset. All runs are traced in LangSmith.

Usage:
    python agent/agent.py

Requires in .env:
    ANTHROPIC_API_KEY=sk-ant-...
    LANGCHAIN_API_KEY=ls-...
    LANGCHAIN_PROJECT=maison-beaute-monitoring
"""

import os
import json
import pandas as pd
import numpy as np
from dotenv import load_dotenv

load_dotenv()

os.environ["LANGCHAIN_TRACING_V2"] = "true"
os.environ["LANGCHAIN_PROJECT"]    = os.getenv("LANGCHAIN_PROJECT", "maison-beaute-monitoring")

from langchain.tools import tool
from langgraph.prebuilt import create_react_agent
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder

ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY")
OPENAI_API_KEY    = os.getenv("OPENAI_API_KEY")

if ANTHROPIC_API_KEY:
    from langchain_anthropic import ChatAnthropic
    llm = ChatAnthropic(model="claude-haiku-4-5-20251001", max_tokens=2000, temperature=0)
    print("Agent using: Claude Haiku")
else:
    from langchain_openai import ChatOpenAI
    llm = ChatOpenAI(model="gpt-4o-mini", max_tokens=2000, temperature=0)
    print("Agent using: GPT-4o-mini")

# ── Load data ──────────────────────────────────────────────────────────────────
BASE = "data"
orders_df    = pd.read_csv(f"{BASE}/raw/orders.csv")
customers_df = pd.read_csv(f"{BASE}/raw/customers.csv")
chatbot_df   = pd.read_csv(f"{BASE}/raw/chatbot_logs.csv")
email_df     = pd.read_csv(f"{BASE}/raw/email_campaigns.csv")
monthly_df   = pd.read_csv(f"{BASE}/processed/monthly_summary.csv")
with open(f"{BASE}/processed/summary_stats.json") as f:
    summary_stats = json.load(f)

# ── Tools ──────────────────────────────────────────────────────────────────────

@tool
def get_summary_stats(query: str = "") -> str:
    """Returns high-level KPIs: total revenue, orders, AOV, customers, repeat rate, return rate."""
    return json.dumps(summary_stats, indent=2)


@tool
def get_monthly_trend(metric: str = "revenue_eur") -> str:
    """
    Returns monthly trend for a metric.
    Valid options: revenue_eur, orders, avg_order_value, total_margin, return_rate_pct
    """
    valid = ["revenue_eur", "orders", "avg_order_value", "total_margin", "return_rate_pct"]
    if metric not in valid:
        return f"Invalid metric. Choose from: {valid}"
    return monthly_df[["month", metric]].to_json(orient="records", indent=2)


@tool
def get_top_products(top_n: int = 5) -> str:
    """Returns the top N products by estimated revenue contribution."""
    counts, revenues = {}, {}
    for _, row in orders_df.iterrows():
        ids = row["product_ids"].split("|")
        rev_each = row["revenue_eur"] / len(ids)
        for pid in ids:
            counts[pid]   = counts.get(pid, 0) + 1
            revenues[pid] = revenues.get(pid, 0) + rev_each

    products_df = pd.read_csv(f"{BASE}/raw/products.csv")
    perf = []
    for _, p in products_df.iterrows():
        perf.append({
            "product_id":  p["id"],
            "name":        p["name"],
            "category":    p["category"],
            "price_eur":   p["price"],
            "margin_pct":  p["margin_pct"],
            "order_count": counts.get(p["id"], 0),
            "est_revenue": round(revenues.get(p["id"], 0), 2),
        })
    df = pd.DataFrame(perf).sort_values("est_revenue", ascending=False)
    return df.head(top_n).to_json(orient="records", indent=2)


@tool
def get_channel_performance(query: str = "") -> str:
    """Returns revenue, orders, and AOV broken down by acquisition channel."""
    perf = orders_df.groupby("channel").agg(
        orders=("order_id", "count"),
        revenue=("revenue_eur", "sum"),
        avg_ov=("revenue_eur", "mean"),
    ).reset_index()
    perf["avg_ov"]        = perf["avg_ov"].round(2)
    perf["revenue_share"] = (perf["revenue"] / perf["revenue"].sum() * 100).round(1)
    return perf.sort_values("revenue", ascending=False).to_json(orient="records", indent=2)


@tool
def get_customer_segments(query: str = "") -> str:
    """Returns customer breakdown by age group, skin type, and country with LTV per segment."""
    by_age = customers_df.groupby("age_group").agg(
        customers=("customer_id", "count"),
        avg_ltv=("ltv_eur", "mean"),
        avg_orders=("order_count", "mean"),
    ).reset_index()
    by_age["avg_ltv"]    = by_age["avg_ltv"].round(2)
    by_age["avg_orders"] = by_age["avg_orders"].round(2)

    by_skin = customers_df.groupby("skin_type").agg(
        customers=("customer_id", "count"),
        avg_ltv=("ltv_eur", "mean"),
    ).reset_index()
    by_skin["avg_ltv"] = by_skin["avg_ltv"].round(2)

    return json.dumps({
        "by_age_group": by_age.to_dict(orient="records"),
        "by_skin_type": by_skin.to_dict(orient="records"),
    }, indent=2)


@tool
def get_chatbot_performance(query: str = "") -> str:
    """Returns chatbot KPIs: resolution rate, escalation rate, latency, confidence, by intent."""
    overall = {
        "total_sessions":       len(chatbot_df),
        "resolution_rate_pct":  round(chatbot_df["resolved"].mean() * 100, 1),
        "escalation_rate_pct":  round(chatbot_df["escalated_human"].mean() * 100, 1),
        "avg_latency_ms":       int(chatbot_df["latency_ms"].mean()),
        "avg_confidence":       round(chatbot_df["confidence_score"].mean(), 3),
        "thumbs_up_rate_pct":   round(chatbot_df["thumbs_up"].mean() * 100, 1),
    }
    by_intent = chatbot_df.groupby("intent").agg(
        sessions=("session_id", "count"),
        resolution_rate=("resolved", "mean"),
        avg_confidence=("confidence_score", "mean"),
    ).reset_index()
    by_intent["resolution_rate"] = (by_intent["resolution_rate"] * 100).round(1)
    by_intent["avg_confidence"]  = by_intent["avg_confidence"].round(3)
    return json.dumps({"overall": overall, "by_intent": by_intent.to_dict(orient="records")}, indent=2)


@tool
def get_email_performance(query: str = "") -> str:
    """Returns email campaign performance: open rates, CTR, conversions, revenue per campaign."""
    best  = email_df.loc[email_df["conv_rate_pct"].idxmax(), "campaign_name"]
    worst = email_df.loc[email_df["conv_rate_pct"].idxmin(), "campaign_name"]
    return json.dumps({
        "avg_open_rate_pct": round(email_df["open_rate_pct"].mean(), 1),
        "avg_conv_rate_pct": round(email_df["conv_rate_pct"].mean(), 2),
        "best_campaign":     best,
        "worst_campaign":    worst,
        "campaigns":         email_df.to_dict(orient="records"),
    }, indent=2)


# ── Agent setup ────────────────────────────────────────────────────────────────
tools = [
    get_summary_stats, get_monthly_trend, get_top_products,
    get_channel_performance, get_customer_segments,
    get_chatbot_performance, get_email_performance,
]

SYSTEM = """You are a senior business analyst for Maison Beauté, a luxury beauty e-commerce startup.

Use ALL available tools to retrieve data before writing insights. Do not guess numbers — always call a tool first.

Generate exactly 7 numbered business insights. Each insight MUST follow this exact format:

INSIGHT [N]: [Short title]
Data: [Specific numbers from the tools]
What this means: [Business interpretation in 1-2 sentences]
Action: [One concrete next step for the CEO]

Cover: revenue trends, top products, channels, customer segments, chatbot performance, email performance, and one cross-cutting observation."""

# ── Agent setup ────────────────────────────────────────────────────────────────
agent_executor = create_react_agent(llm, tools, prompt=SYSTEM)


def run_agent() -> str:
    """Run the agent and return the insights string."""
    print("\n" + "="*60)
    print("MAISON BEAUTÉ — BUSINESS INTELLIGENCE AGENT")
    print("="*60 + "\n")

    result = agent_executor.invoke({
        "messages": [(
            "human",
            "Analyse all available data for Maison Beauté and generate "
            "7 business insights for the CEO. Use every tool before writing. "
            "Be specific with numbers in every insight."
        )]
    })
    insights = result["messages"][-1].content

    os.makedirs("agent", exist_ok=True)
    with open("agent/insights_output.md", "w") as f:
        f.write("# Maison Beauté — AI-Generated Business Insights\n\n")
        f.write(f"*Generated by agent.py · {pd.Timestamp.now().strftime('%Y-%m-%d %H:%M')}*\n\n---\n\n")
        f.write(insights)

    print("\n" + "="*60)
    print(insights)
    print("\n✅ Saved to agent/insights_output.md")
    return insights


if __name__ == "__main__":
    run_agent()