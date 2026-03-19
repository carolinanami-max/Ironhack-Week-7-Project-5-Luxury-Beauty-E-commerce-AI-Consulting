# Evaluation Report — Maison Beauté AI Agent
*Generated: 2026-03-19 · Judge model: claude-haiku-4-5-20251001*

---
## 1. Judge prompt design
The judge evaluates each insight on four criteria:
- **Relevance** — does the insight address a real business problem for a luxury beauty startup?
- **Accuracy** — are the numbers plausible and internally consistent?
- **Actionability** — is the recommended action specific and achievable for a <10 person team?
- **Clarity** — would a non-technical founder understand it immediately?

Each criterion is scored 1–5. Overall = mean of the four scores.

## 2. Evaluation results
| Insight | Relevance | Accuracy | Actionability | Clarity | Overall |
|---------|-----------|----------|---------------|---------|----------|
| Q4 Revenue Acceleration Masks Underlying | 4 | 4 | 3 | 5 | 4.0 |
| Skincare Dominance Drives Profitability; | 4 | 3 | 4 | 5 | 4.0 |
| Instagram & Referral Channels Equally Po | 5 | 4 | 4 | 5 | 4.5 |
| Exceptional Customer Loyalty Masks Quali | 4 | 3 | 4 | 5 | 4.0 |
| Chatbot Excels at Transactional Queries; | 5 | 4 | 4 | 5 | 4.5 |
| Email Campaigns Show Extreme Performance | 5 | 4 | 5 | 5 | 4.75 |
| Customer Acquisition Efficiency Declinin | 4 | 3 | 4 | 4 | 3.75 |

### Summary statistics
| Criterion | Mean | Min | Max |
|-----------|------|-----|-----|
| Relevance | 4.43 | 4 | 5 |
| Accuracy | 3.57 | 3 | 4 |
| Actionability | 4.0 | 3 | 5 |
| Clarity | 4.86 | 4 | 5 |
| Overall | 4.21 | 3.75 | 4.75 |

**Best-scoring insight:** Email Campaigns Show Extreme Performance Variance; Seasonal Peaks Outperform Product Campaigns**

**Lowest-scoring insight:** Customer Acquisition Efficiency Declining; Repeat Revenue Masking Growth Plateau**

## 3. Bias awareness
Using an LLM as judge introduces several known biases:

- **Self-preference bias**: Claude as judge may favour Claude-generated insights. Mitigation: use a different model family as judge if possible.
- **Verbosity bias**: LLM judges tend to score longer, more detailed responses higher regardless of actual quality. Mitigation: the prompt explicitly defines criteria rather than asking for open-ended quality assessment.
- **Recency bias**: The judge may score later insights differently due to context drift. Mitigation: each insight is evaluated independently in a fresh prompt.
- **Calibration**: Scores of 4-5 may cluster due to LLMs being reluctant to give harsh scores. A human spot-check of 2-3 insights is recommended.

## 4. Recommendations
- **Improve lowest-scoring insight**: Add more specific numbers and a clearer action verb.
- **Add a reference baseline**: Compare agent insights against a human analyst's insights on the same data to calibrate the judge.
- **Expand the dataset**: 10 examples is the minimum — 30+ would give statistically meaningful score distributions.
- **Multi-judge approach**: Run the same insights through GPT-4o as a second judge and compare scores to reduce self-preference bias.
