# Screening Model Selection V3

## Decision

No model is promoted or registered. Phase 14F-3 is a research-only comparison
over synthetic, evaluation-ineligible data. The intentionally negative decision
preserves the application’s existing model contracts and human-review boundary.

## Evidence summary

| Family | Actual evidence | Decision |
|---|---|---|
| TF-IDF / lexical | Full clean test, strong synthetic baseline; challenge shortcut risk | Retain as baseline only |
| Frozen SBERT | Full clean cache and grouped retrieval, weaker synthetic classification | Retain for comparison |
| Fine-tuned SBERT | Full clean cache; modestly better than frozen SBERT in this copy | No promotion |
| Original/contextual BERT | Local offline bounded probes, domain/threshold concerns | No promotion |
| Hybrid HGB/RF/logistic/MLP | Full clean synthetic feature comparisons | Research checkpoints only |
| RankNet | Bounded pairwise experiment; lower ranking metrics than tree baselines | Research reference only |
| XGBoost/LightGBM | Not installed in the isolated environment | Blocked |

The synthetic four-template challenge is the most useful current failure
diagnostic: several models over-score negated, aspirational, irrelevant,
missing-mandatory and misleading-title cases. This is evidence that the current
data and features do not support a credible production choice.

## Required next gate

Approve a licensed and anonymized human-labelled dataset, record provenance and
consent, prevent candidate/job/template leakage, annotate evidence and
abstention, freeze a challenge set, then repeat the comparison with independent
error analysis and lawful fairness review. Until then, no result should drive
automatic rejection or be presented as a hiring probability.
