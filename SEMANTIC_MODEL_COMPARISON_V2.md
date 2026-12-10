# Semantic Model Comparison V2

The comparison is recorded in
`reports/screening_semantic_comparison_v2.json`. It uses 61 validation and 63
test pairs across eight job groups from the synthetic Phase 14C-4 reference.
Thresholds were selected on the validation sample only.

| Model | Macro-F1 | NDCG@5 | NDCG@10 | Recall@5 | Status |
|---|---:|---:|---:|---:|---|
| TF-IDF cosine | 0.4348 | 0.5250 | 0.7280 | 0.6042 | Sample baseline |
| Frozen SBERT | 0.4569 | 0.4431 | 0.7279 | 0.4479 | Sample, passed |
| Fine-tuned SBERT | 0.3873 | 0.5715 | 0.7753 | 0.6042 | Sample, passed |
| Original BERT cross-encoder | 0.6716 | 0.7608 | 0.8811 | 0.7604 | Sample, passed |
| Contextual BERT cross-encoder | 0.7116 | 0.7865 | 0.8577 | 0.8542 | Sample, passed |

FAISS retrieval Recall@5 was 0.6146 for frozen SBERT and 0.5833 for fine-tuned
SBERT on the same bounded sample. All candidates outside Top-K remain retained
for review by the research workflow.

Loading/inference observations:

- Frozen SBERT: 6.14 seconds load, 4.03 seconds inference, peak RSS about 653 MB.
- Fine-tuned SBERT: 0.37 seconds load, 3.96 seconds inference, peak RSS about 758 MB.
- Original BERT: 1.21 seconds load, 20.13 seconds inference, peak RSS about 1.23 GB.
- Contextual BERT: 0.69 seconds load, 19.54 seconds inference, peak RSS about 1.24 GB.

These figures are bounded local measurements, not production capacity claims.
The binary mapping of BERT labels (`Potential Fit`/`Good Fit`) is an evaluation
adapter only. Scores are not hiring probabilities.

