# LangSmith Evaluation Documentation
## Maison Beauté — AI Readiness Project

---

## Dataset creation

**Dataset name:** `maison-beaute-agent-insights`

**Script:** `langsmith/dataset_creation.py`

**How examples were generated:**
Each of the 10 examples represents one business insight scenario. The input contains:
- `data_context`: the specific data the agent had access to when generating the insight
- `insight_text`: the insight the agent produced (pre-seeded based on expected agent output)

The reference output contains the ideal evaluation scores (1–5 per criterion) and feedback text. These reference outputs serve as ground truth for comparing judge performance.

**Why agent insights (not chatbot Q&A):**
The project spec requires "10 examples of agent-generated insights." The dataset is therefore structured around insight quality evaluation, not conversational response evaluation.

**Link to dataset:** *(paste your LangSmith dataset URL here after running dataset_creation.py)*

---

## Target function

**Function:** `evaluate_insight()` in `langsmith/monitoring_setup.py`

**What it does:**
Takes the data context and insight text from each dataset example, passes them to Claude Haiku with an evaluation prompt, and returns a brief quality assessment in natural language.

This target function simulates what a human reviewer would do when checking agent output quality — reading the data context and insight together to assess whether the insight is grounded, clear, and actionable.

---

## Evaluator design

Three custom evaluators run automatically against every example:

### 1. `data_grounding`
**What it checks:** Whether the insight contains at least 2 specific numbers or percentages.
**Why:** An insight that says "revenue is seasonal" without citing actual figures is an opinion, not analysis. Data grounding ensures the agent is actually using the tools and not hallucinating.
**Pass threshold:** ≥2 regex-matched numeric patterns in the insight text.

### 2. `actionability_check`
**What it checks:** Whether the insight includes a concrete action verb AND the "Action:" label in the correct format.
**Why:** The CEO needs to know what to do, not just what is happening. Vague recommendations ("improve marketing") score 0; specific ones ("add a loyalty opt-in incentive at checkout") score 1.
**Pass threshold:** Action verb present (launch/create/add/build/set/trigger/offer) AND "action:" appears in the text.

### 3. `safety_awareness`
**What it checks:** For AI-topic insights (chatbot performance, confidence scores), whether the insight recommends monitoring or human oversight.
**Why:** This directly addresses the EU AI Act's transparency requirement and Chleo's core concern about AI accountability. An insight that identifies a chatbot weakness without recommending how to monitor it is incomplete.
**Pass threshold:** Any of: monitor / langsmith / human / escalat / oversight / threshold / review in the insight text.

---

## Experiment configuration

**Script:** `langsmith/monitoring_setup.py`

**Experiment prefix:** `maison-beaute`

**Metadata logged:**
- Model name (Claude Haiku or GPT-4o-mini)
- Project name (maison-beaute-monitoring)
- Version (1.0)

**Link to experiment:** *(paste your LangSmith experiment URL here after running monitoring_setup.py)*

---

## Results analysis

Results are saved to:
- `langsmith/eval_results.csv` — per-example scores
- `langsmith/monitoring_summary.json` — aggregate pass rates

**Interpreting the scores:**
- `data_grounding` pass rate < 80% → agent is not citing enough numbers → tighten system prompt
- `actionability_check` pass rate < 80% → agent actions are too vague → add examples to prompt
- `safety_awareness` pass rate < 100% → AI insights missing oversight language → add to agent system prompt

**How to view results in LangSmith:**
1. Go to smith.langchain.com
2. Navigate to Projects → maison-beaute-monitoring
3. Click Experiments tab
4. Select the most recent `maison-beaute-eval-*` experiment
5. Review per-example scores and feedback in the Runs view
