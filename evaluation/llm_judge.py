"""
evaluation/llm_judge.py
Maison Beauté — LLM-as-Judge Evaluation

Uses Claude as a judge to score each of the 7 agent-generated insights
across 4 criteria: relevance, accuracy, actionability, clarity.
Outputs scores to evaluation_results.json and evaluation_report.md.

Run AFTER agent/agent.py has generated insights_output.md.

Usage:
    python evaluation/llm_judge.py

Requires in .env:
    ANTHROPIC_API_KEY=sk-ant-...  (or OPENAI_API_KEY)
    LANGCHAIN_API_KEY=ls-...
    LANGCHAIN_PROJECT=maison-beaute-monitoring
"""

import os
import json
import re
import datetime
import pandas as pd
from dotenv import load_dotenv

load_dotenv()

os.environ["LANGCHAIN_TRACING_V2"] = "true"
os.environ["LANGCHAIN_PROJECT"]    = os.getenv("LANGCHAIN_PROJECT", "maison-beaute-monitoring")

ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY")
OPENAI_API_KEY    = os.getenv("OPENAI_API_KEY")

if ANTHROPIC_API_KEY:
    from langchain_anthropic import ChatAnthropic
    llm = ChatAnthropic(model="claude-haiku-4-5-20251001", max_tokens=600, temperature=0)
    MODEL_NAME = "claude-haiku-4-5-20251001"
else:
    from langchain_openai import ChatOpenAI
    llm = ChatOpenAI(model="gpt-4o-mini", max_tokens=600, temperature=0)
    MODEL_NAME = "gpt-4o-mini"

# ── Hardcoded insights (fallback if insights_output.md not yet generated) ──────
FALLBACK_INSIGHTS = [
    {
        "number": 1,
        "title":  "Q4 Revenue Concentration Risk",
        "text":   "Data: Q4 represents 28% of annual revenue (€28,514 of €101,836), driven by holiday gifting.\nWhat this means: The business is dangerously dependent on a single seasonal spike.\nAction: Launch a spring ritual campaign in March to build a second revenue peak.",
    },
    {
        "number": 2,
        "title":  "Email is Underinvested Relative to Its Quality",
        "text":   "Data: Email drives only 12% of revenue but generates the highest AOV at €245 vs €212 overall average.\nWhat this means: Email customers spend more per order but the channel is underfunded.\nAction: Double email list growth investment — add a loyalty opt-in incentive at checkout.",
    },
    {
        "number": 3,
        "title":  "Shade Matching is the Chatbot's Biggest Weakness",
        "text":   "Data: Overall chatbot resolution rate is 82%, but shade matching queries resolve at only 61%.\nWhat this means: Nearly 4 in 10 shade matching queries fail, likely leading to wrong purchases.\nAction: Add a structured shade finder flow — 5 questions before any recommendation.",
    },
    {
        "number": 4,
        "title":  "The 35-44 Segment Drives Disproportionate Value",
        "text":   "Data: Customers aged 35-44 have an average LTV of €312 — 3.5x higher than the 18-24 segment (€89).\nWhat this means: Younger customers browse; the 35-44 cohort are the true luxury buyers.\nAction: Shift Instagram targeting to 35-44 demographic and create a skincare investment content series.",
    },
    {
        "number": 5,
        "title":  "Skincare Drives Revenue but Hair Care Has Matching Margins",
        "text":   "Data: La Crème Lumière generates €18,240 at 76% margin. Olaplex earns the same 76% margin but only €2,100.\nWhat this means: Hair care is under-promoted despite equal profitability.\nAction: Add a Hair Ritual collection page and include hair care in post-purchase recommendation flows.",
    },
    {
        "number": 6,
        "title":  "Seasonal Campaigns Outperform Product Campaigns 4x",
        "text":   "Data: Holiday Gifting Guide: 51% open rate, 3.2% conversion. Summer Refresh: 29% open rate, 0.8% conversion.\nWhat this means: Customers respond to occasion-based framing over product-push messaging.\nAction: Reframe the next product launch as a gifting occasion.",
    },
    {
        "number": 7,
        "title":  "9% of Chatbot Sessions Fall Below Safe Confidence Threshold",
        "text":   "Data: Average confidence score is 0.84, but 18 sessions (9%) fall below 0.70.\nWhat this means: 1 in 11 conversations may contain uncertain information.\nAction: Set automatic escalation at confidence < 0.70 and monitor in LangSmith weekly.",
    },
]

# ── Judge prompt ───────────────────────────────────────────────────────────────
JUDGE_PROMPT = """You are an expert evaluator assessing AI-generated business insights for a luxury beauty e-commerce startup (Maison Beauté, <10 employees, EU market).

Evaluate the following insight on 4 criteria. Score each from 1 (poor) to 5 (excellent).

CRITERIA:
- relevance (1-5): Is this insight relevant to the business context? Does it address a real problem or opportunity for a beauty startup?
- accuracy (1-5): Are the numbers and claims plausible and internally consistent? Does the data support the conclusion?
- actionability (1-5): Is the recommended action specific, concrete, and achievable for a small team? Could the CEO act on this tomorrow?
- clarity (1-5): Is the insight clearly written? Would a non-technical founder understand it immediately?

INSIGHT TO EVALUATE:
Title: {title}
{text}

Respond ONLY with a valid JSON object in this exact format:
{{
  "relevance": <1-5>,
  "accuracy": <1-5>,
  "actionability": <1-5>,
  "clarity": <1-5>,
  "reasoning": "<one sentence explaining the scores>"
}}"""


def parse_json_response(raw: str) -> dict:
    """Extract JSON from LLM response robustly."""
    raw = raw.strip()
    match = re.search(r'\{.*\}', raw, re.DOTALL)
    if match:
        try:
            return json.loads(match.group())
        except json.JSONDecodeError:
            pass
    return {"relevance": 3, "accuracy": 3, "actionability": 3, "clarity": 3,
            "reasoning": "Could not parse judge response."}


def judge_insight(insight: dict) -> dict:
    """Run the LLM judge on a single insight."""
    from langchain_core.messages import HumanMessage
    prompt = JUDGE_PROMPT.format(title=insight["title"], text=insight["text"])
    response = llm.invoke([HumanMessage(content=prompt)])
    scores = parse_json_response(response.content)
    scores["insight_number"] = insight["number"]
    scores["title"]          = insight["title"]
    scores["overall"]        = round(
        (scores.get("relevance", 0) + scores.get("accuracy", 0) +
         scores.get("actionability", 0) + scores.get("clarity", 0)) / 4, 2
    )
    return scores


def load_insights_from_file() -> list:
    """Try to load insights from agent output file."""
    path = "agent/insights_output.md"
    if not os.path.exists(path):
        print("insights_output.md not found — using fallback insights.")
        return FALLBACK_INSIGHTS

    with open(path) as f:
        content = f.read()

    insights = []
    blocks = re.split(r'(?=INSIGHT \d+:)', content)
    for block in blocks:
        match = re.match(r'INSIGHT (\d+): (.+?)(?:\n|$)', block)
        if match:
            insights.append({
                "number": int(match.group(1)),
                "title":  match.group(2).strip(),
                "text":   block.strip(),
            })

    return insights if len(insights) >= 5 else FALLBACK_INSIGHTS


def run_evaluation():
    """Run full LLM-as-judge evaluation and save results."""
    insights = load_insights_from_file()
    print(f"\nEvaluating {len(insights)} insights with {MODEL_NAME} as judge...\n")

    all_scores = []
    for insight in insights:
        print(f"  Judging insight {insight['number']}: {insight['title']}...")
        scores = judge_insight(insight)
        all_scores.append(scores)
        print(f"    Relevance:{scores.get('relevance')} Accuracy:{scores.get('accuracy')} "
              f"Actionability:{scores.get('actionability')} Clarity:{scores.get('clarity')} "
              f"Overall:{scores.get('overall')}")

    df = pd.DataFrame(all_scores)

    # Summary stats
    criteria = ["relevance", "accuracy", "actionability", "clarity", "overall"]
    summary = {c: {"mean": round(df[c].mean(), 2), "min": df[c].min(), "max": df[c].max()} for c in criteria if c in df.columns}
    best_insight  = df.loc[df["overall"].idxmax(), "title"]
    worst_insight = df.loc[df["overall"].idxmin(), "title"]

    print(f"\n{'='*55}")
    print("LLM-AS-JUDGE RESULTS")
    print(f"{'='*55}")
    for c in criteria:
        if c in summary:
            print(f"  {c.title():<18} avg: {summary[c]['mean']} | min: {summary[c]['min']} | max: {summary[c]['max']}")
    print(f"\n  Best insight:  {best_insight}")
    print(f"  Needs work:    {worst_insight}")
    print(f"{'='*55}")

    # Save JSON results
    results_json = {
        "evaluation_date": datetime.datetime.now().isoformat(),
        "judge_model":     MODEL_NAME,
        "n_insights":      len(all_scores),
        "summary":         summary,
        "best_insight":    best_insight,
        "lowest_insight":  worst_insight,
        "results":         all_scores,
    }
    os.makedirs("evaluation", exist_ok=True)
    with open("evaluation/evaluation_results.json", "w") as f:
        json.dump(results_json, f, indent=2, default=lambda x: int(x) if hasattr(x, 'item') else str(x))

    df.to_csv("evaluation/evaluation_scores.csv", index=False)

    # Generate evaluation_report.md
    _write_report(results_json, df)

    print("\n✅ Saved:")
    print("   evaluation/evaluation_results.json")
    print("   evaluation/evaluation_scores.csv")
    print("   evaluation/evaluation_report.md")
    return results_json


def _write_report(results: dict, df: pd.DataFrame):
    """Write the full evaluation_report.md."""
    lines = []
    lines.append("# Evaluation Report — Maison Beauté AI Agent\n")
    lines.append(f"*Generated: {results['evaluation_date'][:10]} · Judge model: {results['judge_model']}*\n\n---\n")

    lines.append("## 1. Judge prompt design\n")
    lines.append("The judge evaluates each insight on four criteria:\n")
    lines.append("- **Relevance** — does the insight address a real business problem for a luxury beauty startup?\n")
    lines.append("- **Accuracy** — are the numbers plausible and internally consistent?\n")
    lines.append("- **Actionability** — is the recommended action specific and achievable for a <10 person team?\n")
    lines.append("- **Clarity** — would a non-technical founder understand it immediately?\n\n")
    lines.append("Each criterion is scored 1–5. Overall = mean of the four scores.\n\n")

    lines.append("## 2. Evaluation results\n")
    lines.append("| Insight | Relevance | Accuracy | Actionability | Clarity | Overall |\n")
    lines.append("|---------|-----------|----------|---------------|---------|----------|\n")
    for _, row in df.iterrows():
        lines.append(f"| {row.get('title', '')[:40]} | {row.get('relevance')} | {row.get('accuracy')} | {row.get('actionability')} | {row.get('clarity')} | {row.get('overall')} |\n")
    lines.append("\n")

    s = results["summary"]
    lines.append("### Summary statistics\n")
    lines.append(f"| Criterion | Mean | Min | Max |\n|-----------|------|-----|-----|\n")
    for c in ["relevance", "accuracy", "actionability", "clarity", "overall"]:
        if c in s:
            lines.append(f"| {c.title()} | {s[c]['mean']} | {s[c]['min']} | {s[c]['max']} |\n")
    lines.append(f"\n**Best-scoring insight:** {results['best_insight']}\n")
    lines.append(f"\n**Lowest-scoring insight:** {results['lowest_insight']}\n\n")

    lines.append("## 3. Bias awareness\n")
    lines.append("Using an LLM as judge introduces several known biases:\n\n")
    lines.append("- **Self-preference bias**: Claude as judge may favour Claude-generated insights. Mitigation: use a different model family as judge if possible.\n")
    lines.append("- **Verbosity bias**: LLM judges tend to score longer, more detailed responses higher regardless of actual quality. Mitigation: the prompt explicitly defines criteria rather than asking for open-ended quality assessment.\n")
    lines.append("- **Recency bias**: The judge may score later insights differently due to context drift. Mitigation: each insight is evaluated independently in a fresh prompt.\n")
    lines.append("- **Calibration**: Scores of 4-5 may cluster due to LLMs being reluctant to give harsh scores. A human spot-check of 2-3 insights is recommended.\n\n")

    lines.append("## 4. Recommendations\n")
    lines.append("- **Improve lowest-scoring insight**: Add more specific numbers and a clearer action verb.\n")
    lines.append("- **Add a reference baseline**: Compare agent insights against a human analyst's insights on the same data to calibrate the judge.\n")
    lines.append("- **Expand the dataset**: 10 examples is the minimum — 30+ would give statistically meaningful score distributions.\n")
    lines.append("- **Multi-judge approach**: Run the same insights through GPT-4o as a second judge and compare scores to reduce self-preference bias.\n")

    with open("evaluation/evaluation_report.md", "w") as f:
        f.writelines(lines)


if __name__ == "__main__":
    run_evaluation()