# Screening Semantic Training V3

## Executed local evaluation

Frozen and fine-tuned Sentence-BERT artifacts were loaded from local paths with
CPU-only, local-files-only inference. Embeddings were cached for 2,926 unique
texts without modifying either checkpoint. Full clean-copy metrics are in
`reports/screening_semantic_evaluation_v3.json`.

The original and contextual BERT cross-encoders also loaded and inferred
offline. Because each checkpoint is approximately 439 MB and CPU inference is
slow, the comparison is bounded to 32 validation and 32 test records per model.
Both models passed local loading/inference. Their bounded macro-F1 values were
0.4182 and 0.4074 respectively; their bounded positive mapping saturated at a
validation threshold near 1.0 and produced a 1.0 false-positive rate on that
small test prefix. This is useful evidence of evaluation-adapter and domain
shift problems, not a general accuracy estimate.

TF-IDF is included as a reproducible lexical baseline. Semantic scores are not
converted into hiring probabilities. Negation, aspiration, familiarity and
missing evidence remain explicit review signals in the feature layer.

## Training plan, not executed

The Colab templates under `evaluation/phase14f3/notebooks/` describe approved
future training only. They require a licensed, anonymized human-labelled
dataset, immutable group-safe splits, hard-negative annotations, deterministic
seeds, checkpoint hashes and an untouched final challenge. No new model was
trained in this phase and no original artifact was overwritten.

## Limitations

The current 4,615-record source is synthetic, derived from one public-reference
template family and evaluation-ineligible. The 56-record challenge is synthetic
too. Independent annotation, real-world calibration, cross-domain robustness
and lawful fairness evaluation remain blocked.
