# Screening Model Selection V2

## Actual Phase 14D comparison

| Candidate | Macro-F1 | NDCG@10 | Recall@5 | Status |
|---|---:|---:|---:|---|
| TF-IDF + logistic regression | 0.9756 | 0.9880 | 0.9761 | Synthetic development baseline |
| Structured random forest | 0.9580 | 0.9802 | 0.9806 | Synthetic development baseline |
| Null-aware weighted fusion | 0.9213 | 0.9705 | 0.9648 | Architecture proof, not selected |

These values come from the held-out split of the synthetic public development
reference. They do not justify model promotion or production use. The strong
scores are consistent with template and keyword shortcuts; the benchmark is not
independent evaluation evidence.

## Selection gate

A model may be considered only after it improves a locked independent benchmark,
preserves abstention and missingness behavior, passes hard-negative and benign
case review gates, documents license/provenance, and has acceptable CPU/memory
and fairness measurements. Existing application models remain unchanged.

SBERT/FAISS, cross-encoder reranking and LambdaMART were not selected in this
phase: the semantic comparison was not run under the bounded resource and
historical-overlap gate; no approved independent claim benchmark was available;
LightGBM is not installed.

