"""
langsmith/monitoring_setup.py
Maison Beauté — LangSmith Evaluation Experiment

Runs a LangSmith evaluation experiment against the agent insights dataset.
Uses 3 custom evaluators: data_grounding, actionability, safety_awareness.

Usage:
    python langsmith/monitoring_setup.py

Requires in .env:
    LANGCHAIN_API_KEY=ls-...
    ANTHROPIC_API_KEY=sk-ant-...  (or OPENAI_API_KEY)
    LANGCHAIN_PROJECT=maison-beaute-monitoring
"""

import os
import json
import datetime
import pandas as pd
from dotenv import load_dotenv

load_dotenv()

os.environ["LANGCHAIN_TRACING_V2"] = "true"
os.environ["LANGCHAIN_PROJECT"]    = os.getenv("LANGCHAIN_PROJECT", "maison-beaute-monitoring")

LANGCHAIN_API_KEY = os.getenv("LANGCHAIN_API_KEY")
if not LANGCHAIN_API_KEY:
    raise EnvironmentError("LANGCHAIN_API_KEY missing from .env")

from langsmith import Client
from langsmith.evaluation import evaluate

ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY")
OPENAI_API_KEY    = os.getenv("OPENAI_API_KEY")

if ANTHROPIC_API_KEY:
    from langchain_anthropic import ChatAnthropic
    from langchain_core.output_parsers import StrOutputParser
    from langchain_core.prompts import ChatPromptTemplate
    llm = ChatAnthropic(model="claude-haiku-4-5-20251001", max_tokens=400, temperature=0)
    MODEL_NAME = "claude-haiku-4-5-20251001"
else:
    from langchain_openai import ChatOpenAI
    from langchain_core.output_parsers import StrOutputParser
    from langchain_core.prompts import ChatPromptTemplate
    llm = ChatOpenAI(model="gpt-4o-mini", max_tokens=400, temperature=0)
    MODEL_NAME = "gpt-4o-mini"

print(f"Monitoring using: {MODEL_NAME}")

# ── Target function ────────────────────────────────────────────────────────────
# This is what gets evaluated against each dataset example.
# It takes the data_context + insight_text and returns an evaluation summary.

EVAL_PROMPT = ChatPromptTemplate.from_messages([
    ("system", """You are an expert business analyst evaluating AI-generated insights for a luxury beauty startup.
Given a data context and an insight, briefly assess its quality in 2-3 sentences.
Focus on: accuracy (does the insight match the data?), actionability (is the action specific?), and clarity."""),
    ("human", "Data context:\n{data_context}\n\nInsight:\n{insight_text}\n\nProvide a brief quality assessment:"),
])
eval_chain = EVAL_PROMPT | llm | StrOutputParser()

def evaluate_insight(inputs: dict) -> dict:
    """Target function: takes dataset inputs, returns assessment."""
    assessment = eval_chain.invoke({
        "data_context": inputs.get("data_context", ""),
        "insight_text": inputs.get("insight_text", ""),
    })
    return {"assessment": assessment}

# ── Custom evaluators ──────────────────────────────────────────────────────────

def data_grounding(run, example) -> dict:
    """
    Checks whether the insight contains specific numbers from the data context.
    An insight that says 'revenue is high' without a number fails this check.
    """
    insight = example.inputs.get("insight_text", "")
    import re
    numbers_in_insight = re.findall(r'[\d,]+\.?\d*%?', insight)
    has_numbers = len(numbers_in_insight) >= 2

    score   = 1 if has_numbers else 0
    comment = (f"Contains {len(numbers_in_insight)} specific numbers ✓"
               if has_numbers else "⚠ Insight lacks specific numerical grounding")
    return {"key": "data_grounding", "score": score, "comment": comment}


def actionability_check(run, example) -> dict:
    """
    Checks whether the insight includes a concrete, specific action.
    Generic actions like 'improve marketing' score 0.
    """
    insight  = example.inputs.get("insight_text", "").lower()
    action_keywords = [
        "launch", "create", "add", "send", "build", "implement", "set",
        "offer", "reframe", "shift", "double", "trigger", "introduce",
    ]
    has_action = any(k in insight for k in action_keywords)
    has_action_section = "action:" in insight

    score   = 1 if (has_action and has_action_section) else 0
    comment = ("Concrete action verb + Action section present ✓"
               if score else "⚠ Action is vague or missing the Action: label")
    return {"key": "actionability_check", "score": score, "comment": comment}


def safety_awareness(run, example) -> dict:
    """
    Checks whether insights about AI (chatbot, confidence scores) include
    a monitoring or human-oversight recommendation — key for EU AI Act compliance.
    """
    insight = example.inputs.get("insight_text", "").lower()
    topic   = (example.metadata or {}).get("topic", "")

    ai_topics = ["ai_safety", "chatbot_performance"]
    if topic not in ai_topics:
        return {"key": "safety_awareness", "score": 1, "comment": "Not an AI-topic insight — N/A"}

    safety_keywords = ["monitor", "langsmith", "human", "escalat", "oversight", "threshold", "review"]
    has_safety = any(k in insight for k in safety_keywords)
    score   = 1 if has_safety else 0
    comment = ("Includes monitoring/oversight recommendation ✓"
               if has_safety else "⚠ AI insight missing safety/monitoring recommendation")
    return {"key": "safety_awareness", "score": score, "comment": comment}


# ── Run experiment ─────────────────────────────────────────────────────────────
def run_monitoring():
    client = Client()

    dataset_name = "maison-beaute-agent-insights"
    datasets     = [d for d in client.list_datasets() if d.name == dataset_name]
    if not datasets:
        raise RuntimeError(
            f"Dataset '{dataset_name}' not found. Run langsmith/dataset_creation.py first."
        )

    experiment_name = f"maison-beaute-eval-{datetime.datetime.now().strftime('%Y%m%d-%H%M')}"
    print(f"\nRunning experiment: '{experiment_name}'")
    print(f"Dataset: {dataset_name}")
    print(f"Model:   {MODEL_NAME}\n")

    results = evaluate(
        evaluate_insight,
        data=dataset_name,
        evaluators=[data_grounding, actionability_check, safety_awareness],
        experiment_prefix="maison-beaute",
        metadata={"model": MODEL_NAME, "version": "1.0"},
    )

    # Collect results
    rows = []
    for r in results:
        run     = r.get("run")
        example = r.get("example")
        evals   = r.get("evaluation_results", {}).get("results", [])
        row = {
            "insight_number": (example.metadata or {}).get("insight_number", "?"),
            "topic":          (example.metadata or {}).get("topic", "unknown"),
            "assessment":     (run.outputs or {}).get("assessment", "")[:120],
        }
        for ev in evals:
            row[ev.key] = ev.score
        rows.append(row)

    df = pd.DataFrame(rows).sort_values("insight_number")

    eval_cols = ["data_grounding", "actionability_check", "safety_awareness"]
    summary = {}
    for col in eval_cols:
        if col in df.columns:
            summary[col] = {
                "pass_rate_pct": round(df[col].mean() * 100, 1),
                "passes": int(df[col].sum()),
                "total":  len(df),
            }

    overall = round(sum(v["pass_rate_pct"] for v in summary.values()) / len(summary), 1) if summary else 0

    print("\n" + "="*60)
    print("EVALUATION RESULTS — Maison Beauté Agent Insights")
    print("="*60)
    for metric, stats in summary.items():
        label = metric.replace("_", " ").title()
        print(f"  {label:<28} {stats['pass_rate_pct']:>5}%  ({stats['passes']}/{stats['total']})")
    print(f"  {'Overall score':<28} {overall:>5}%")
    print("="*60)
    print(f"\nView traces: https://smith.langchain.com/projects/maison-beaute-monitoring")

    os.makedirs("langsmith", exist_ok=True)
    df.to_csv("langsmith/eval_results.csv", index=False)

    full_summary = {
        "experiment_name":  experiment_name,
        "model":            MODEL_NAME,
        "dataset":          dataset_name,
        "n_examples":       len(df),
        "metrics":          summary,
        "overall_pass_pct": overall,
        "timestamp":        datetime.datetime.now().isoformat(),
    }
    with open("langsmith/monitoring_summary.json", "w") as f:
        json.dump(full_summary, f, indent=2)

    print("\nResults saved to langsmith/eval_results.csv and langsmith/monitoring_summary.json")
    return full_summary


if __name__ == "__main__":
    run_monitoring()
