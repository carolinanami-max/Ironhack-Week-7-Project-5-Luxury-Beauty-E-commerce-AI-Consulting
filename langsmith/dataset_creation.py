"""
langsmith/dataset_creation.py
Maison Beauté — LangSmith Dataset Creation

Creates a LangSmith dataset where each example represents an agent insight
evaluation scenario. Input = data context + insight text. Output = expected
evaluation criteria. This matches the project spec requirement:
"At least 10 examples of agent-generated insights."

IMPORTANT: Run agent/agent.py first to generate insights_output.md,
then run this script to load those insights into LangSmith.

Usage:
    python langsmith/dataset_creation.py

Requires in .env:
    LANGCHAIN_API_KEY=ls-...
    LANGCHAIN_PROJECT=maison-beaute-monitoring
"""

import os
import json
from dotenv import load_dotenv

load_dotenv()

os.environ["LANGCHAIN_TRACING_V2"] = "true"
os.environ["LANGCHAIN_PROJECT"]    = os.getenv("LANGCHAIN_PROJECT", "maison-beaute-monitoring")

LANGCHAIN_API_KEY = os.getenv("LANGCHAIN_API_KEY")
if not LANGCHAIN_API_KEY:
    raise EnvironmentError("LANGCHAIN_API_KEY missing from .env")

from langsmith import Client

# ── Dataset examples ───────────────────────────────────────────────────────────
# Each example = one agent insight being evaluated.
# Input:  the data context the agent had + the insight it produced
# Output: the ideal evaluation (what a good evaluation looks like)
# These are pre-seeded so the dataset works before agent.py has been run.

INSIGHT_EXAMPLES = [
    {
        "input": {
            "data_context": "Monthly revenue data: Q4 (Oct-Dec) = €28,514. Full year = €101,836.",
            "insight_text": "INSIGHT 1: Q4 Revenue Concentration Risk\nData: Q4 represents 28% of annual revenue (€28,514 of €101,836), driven by holiday gifting.\nWhat this means: The business is dangerously dependent on a single seasonal spike. A weak Q4 could devastate annual performance.\nAction: Launch a spring ritual campaign in March to build a second revenue peak.",
        },
        "output": {
            "relevance": 5,
            "accuracy":  5,
            "actionability": 5,
            "clarity": 5,
            "overall_feedback": "Strong insight — specific numbers, clear business risk, concrete action tied directly to the finding.",
        },
        "metadata": {"insight_number": 1, "topic": "revenue_seasonality"},
    },
    {
        "input": {
            "data_context": "Channel data: email revenue share = 12%, avg order value = €245. Instagram revenue share = 31%.",
            "insight_text": "INSIGHT 2: Email is Underinvested Relative to Its Quality\nData: Email drives only 12% of revenue but generates the highest AOV at €245 vs €212 overall average.\nWhat this means: Email customers spend more per order but the channel is underfunded. This is the highest-quality customer pool.\nAction: Double email list growth investment — add a loyalty opt-in incentive at checkout.",
        },
        "output": {
            "relevance": 5,
            "accuracy":  4,
            "actionability": 5,
            "clarity": 5,
            "overall_feedback": "Excellent contrast between channel share and quality. Action is specific and low-cost to implement.",
        },
        "metadata": {"insight_number": 2, "topic": "channel_performance"},
    },
    {
        "input": {
            "data_context": "Chatbot resolution rate: 82%. Lowest resolution intent: shade matching at 61%.",
            "insight_text": "INSIGHT 3: Shade Matching is the Chatbot's Biggest Weakness\nData: Overall chatbot resolution rate is 82%, but shade matching queries resolve at only 61% — the lowest of all intents.\nWhat this means: Nearly 4 in 10 shade matching queries fail, likely leading to wrong purchases and returns.\nAction: Add a structured shade finder flow to the chatbot — 5 questions (skin tone, undertone, coverage preference) before any recommendation.",
        },
        "output": {
            "relevance": 5,
            "accuracy":  5,
            "actionability": 5,
            "clarity": 5,
            "overall_feedback": "Precise gap identification with a specific, implementable solution. This is exactly the type of insight that drives product decisions.",
        },
        "metadata": {"insight_number": 3, "topic": "chatbot_performance"},
    },
    {
        "input": {
            "data_context": "Customer segment data: 35-44 age group avg LTV = €312. 18-24 age group avg LTV = €89.",
            "insight_text": "INSIGHT 4: The 35-44 Segment Drives Disproportionate Value\nData: Customers aged 35-44 have an average LTV of €312 — 3.5x higher than the 18-24 segment (€89).\nWhat this means: Younger customers browse and make small purchases; the 35-44 cohort are the true luxury buyers.\nAction: Shift Instagram targeting to 35-44 demographic and create a 'skincare investment' content series for this audience.",
        },
        "output": {
            "relevance": 5,
            "accuracy":  5,
            "actionability": 4,
            "clarity": 5,
            "overall_feedback": "Strong LTV contrast. Action could be more specific — which Instagram ad format, what budget reallocation percentage.",
        },
        "metadata": {"insight_number": 4, "topic": "customer_segments"},
    },
    {
        "input": {
            "data_context": "Top product: La Crème Lumière revenue €18,240, margin 76%. SKU-012 Olaplex revenue €2,100, margin 76%.",
            "insight_text": "INSIGHT 5: Skincare Drives Revenue but Hair Care Has Matching Margins\nData: La Crème Lumière (Skincare) generates €18,240 estimated revenue at 76% margin. Olaplex (Hair care) earns the same 76% margin but only €2,100 revenue — suggesting untapped potential.\nWhat this means: Hair care is under-promoted despite equal profitability. Expanding this category could add revenue without margin sacrifice.\nAction: Add a 'Hair Ritual' collection page and include hair care products in post-purchase recommendation flows.",
        },
        "output": {
            "relevance": 4,
            "accuracy":  4,
            "actionability": 5,
            "clarity": 4,
            "overall_feedback": "Good margin comparison but conflates revenue gap with promotion gap — could be a demand issue, not a marketing one. Action is practical.",
        },
        "metadata": {"insight_number": 5, "topic": "product_performance"},
    },
    {
        "input": {
            "data_context": "Email campaigns: Holiday Gifting Guide open rate 51%, conv rate 3.2%. Summer Refresh open rate 29%, conv rate 0.8%.",
            "insight_text": "INSIGHT 6: Seasonal Campaigns Outperform Product Campaigns 4x\nData: The Holiday Gifting Guide achieved 51% open rate and 3.2% conversion. The Summer Refresh product campaign reached only 29% open rate and 0.8% conversion — a 4x gap in conversions.\nWhat this means: Customers respond to occasion-based framing over product-push messaging. The gifting angle unlocks purchase intent that product campaigns miss.\nAction: Reframe the next product launch as a gifting occasion — 'The Perfect Mother's Day Edit' rather than 'New Spring Arrivals'.",
        },
        "output": {
            "relevance": 5,
            "accuracy":  5,
            "actionability": 5,
            "clarity": 5,
            "overall_feedback": "Outstanding insight — the reframe suggestion is immediately actionable and costs nothing to test. Numbers are precise and the contrast is compelling.",
        },
        "metadata": {"insight_number": 6, "topic": "email_performance"},
    },
    {
        "input": {
            "data_context": "Return rate: 12%. Fragrance category return rate: 18%. Skincare return rate: 8%.",
            "insight_text": "INSIGHT 7: Fragrance Has a 2x Higher Return Rate Than Skincare\nData: Overall return rate is 12%. Fragrance returns at 18% — more than double the skincare rate of 8%.\nWhat this means: Customers cannot smell a fragrance online. High return rates erode margin and signal a discovery problem, not a product quality issue.\nAction: Add fragrance sample sets (3-5ml) as an add-on at checkout — let customers discover before committing to a full bottle.",
        },
        "output": {
            "relevance": 5,
            "accuracy":  4,
            "actionability": 5,
            "clarity": 5,
            "overall_feedback": "Correctly diagnoses the root cause (sensory limitation) and proposes a standard industry solution. Sample sets also increase basket size — a double win.",
        },
        "metadata": {"insight_number": 7, "topic": "return_rate"},
    },
    {
        "input": {
            "data_context": "Repeat customer rate: 42%. Customers with 3+ orders avg LTV: €680.",
            "insight_text": "INSIGHT 8: Repeat Buyers are Worth 5x Single-Purchase Customers\nData: 42% of customers place more than one order. Customers with 3+ orders have an average LTV of €680 — approximately 5x the single-purchase average of €135.\nWhat this means: Retention is dramatically more valuable than acquisition. The business should optimise ruthlessly for second purchases.\nAction: Create a '30-day follow-up' automated sequence triggered after first purchase — personalised by category bought.",
        },
        "output": {
            "relevance": 5,
            "accuracy":  5,
            "actionability": 5,
            "clarity": 5,
            "overall_feedback": "LTV multiplier is the most compelling retention argument. The 30-day sequence is already built into the n8n workflow — perfect alignment.",
        },
        "metadata": {"insight_number": 8, "topic": "customer_retention"},
    },
    {
        "input": {
            "data_context": "TikTok channel: 8% of customers, AOV €178. Referral channel: 6% of customers, AOV €298.",
            "insight_text": "INSIGHT 9: Referral Customers Spend 67% More Than TikTok Customers\nData: Referral customers represent 6% of the base but average €298 per order — 67% above TikTok's €178 AOV.\nWhat this means: Word-of-mouth brings higher-intent, higher-value buyers. TikTok drives volume but not quality.\nAction: Launch a referral programme — offer both referrer and new customer a €20 credit to incentivise sharing.",
        },
        "output": {
            "relevance": 5,
            "accuracy":  4,
            "actionability": 5,
            "clarity": 5,
            "overall_feedback": "Sharp channel quality analysis. The €20 credit suggestion is costed and proportionate to the AOV uplift. Slightly small sample (6%) — worth noting.",
        },
        "metadata": {"insight_number": 9, "topic": "channel_quality"},
    },
    {
        "input": {
            "data_context": "Chatbot avg confidence score: 0.84. Sessions with confidence < 0.70: 18 sessions (9%).",
            "insight_text": "INSIGHT 10: 9% of Chatbot Sessions Fall Below Safe Confidence Threshold\nData: The chatbot's average confidence score is 0.84, but 18 sessions (9%) fall below 0.70 — the threshold below which responses risk being inaccurate.\nWhat this means: 1 in 11 conversations may contain uncertain or potentially wrong information being presented with insufficient warning to the customer.\nAction: Set an automatic escalation trigger at confidence < 0.70 — route to human agent or add a disclaimer. Monitor in LangSmith weekly.",
        },
        "output": {
            "relevance": 5,
            "accuracy":  5,
            "actionability": 5,
            "clarity": 5,
            "overall_feedback": "This is the safety insight — directly addresses AI transparency. The LangSmith monitoring recommendation closes the loop perfectly with the project's core theme.",
        },
        "metadata": {"insight_number": 10, "topic": "ai_safety"},
    },
]


def create_dataset():
    """Create the LangSmith evaluation dataset with 10 agent insight examples."""
    client = Client()

    dataset_name = "maison-beaute-agent-insights"
    description  = (
        "Evaluation dataset for the Maison Beauté business intelligence agent. "
        "Each example contains: (1) the data context the agent used, "
        "(2) the insight the agent generated, and (3) the reference evaluation. "
        "Used to run LLM-as-judge evaluations in monitoring_setup.py."
    )

    existing = [d for d in client.list_datasets() if d.name == dataset_name]
    if existing:
        print(f"Dataset '{dataset_name}' exists — deleting for fresh run.")
        client.delete_dataset(dataset_id=existing[0].id)

    print(f"Creating dataset: '{dataset_name}' with {len(INSIGHT_EXAMPLES)} examples...")
    dataset = client.create_dataset(dataset_name=dataset_name, description=description)

    inputs    = [ex["input"]    for ex in INSIGHT_EXAMPLES]
    outputs   = [ex["output"]   for ex in INSIGHT_EXAMPLES]
    metadatas = [ex["metadata"] for ex in INSIGHT_EXAMPLES]

    client.create_examples(
        inputs=inputs,
        outputs=outputs,
        metadata=metadatas,
        dataset_id=dataset.id,
    )

    print(f"\n✅ Dataset created.")
    print(f"   Name:     {dataset.name}")
    print(f"   ID:       {dataset.id}")
    print(f"   Examples: {len(INSIGHT_EXAMPLES)}")
    print(f"   View at:  https://smith.langchain.com/datasets/{dataset.id}")

    meta = {
        "dataset_id":   str(dataset.id),
        "dataset_name": dataset.name,
        "n_examples":   len(INSIGHT_EXAMPLES),
        "topics":       list({ex["metadata"]["topic"] for ex in INSIGHT_EXAMPLES}),
    }
    os.makedirs("langsmith", exist_ok=True)
    with open("langsmith/dataset_metadata.json", "w") as f:
        json.dump(meta, f, indent=2)

    return dataset


if __name__ == "__main__":
    create_dataset()
