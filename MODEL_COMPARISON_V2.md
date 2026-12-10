# Model Comparison V2

## Selection policy

These are research candidates, not approved downloads or replacements. The
existing local models remain immutable baselines. Any candidate must pass
license/provenance review, offline loading, CPU/memory measurement, domain
evaluation, calibration/abstention checks, and fairness/robustness analysis.

## Candidate matrix

| Candidate | Architecture and verified size | Task | Training requirement | CPU/Colab profile | License | Recommendation |
|---|---|---|---|---|---|---|
| Existing constrained BERT NER | BERT token classification; local config has 12 layers, 768 hidden size, 29 BIO/O labels | 14-category resume extraction | Already trained; no retraining in this phase | Existing CPU baseline; long-document windows increase latency | Local artifact provenance must be recovered from Drive | Keep as frozen baseline; improve relations/evaluation first |
| Existing BERT matching + contextual BERT | BERT sequence classification, 3 labels: No Fit/Potential Fit/Good Fit | Resume-JD fit and contextual matching | Existing local checkpoints | Existing CPU baseline; cross-encoder cost grows with pair count | Local artifact provenance must be recovered | Keep baseline and compare against domain NLI/relevance labels |
| Existing SBERT frozen/fine-tuned | Sentence-transformer bi-encoders with FAISS retrieval | Retrieval and semantic similarity | Existing local checkpoints; hard-negative experiment would require labeled pairs | Efficient after load; current memory/latency is recorded in reports | Local artifact provenance must be recovered | Keep retrieval baseline; evaluate hard negatives and domain drift |
| Existing neural pointwise ranker | Feature ranker plus synthetic calibrator | Candidate reranking | Existing job/candidate labels required for retraining | CPU-friendly tabular inference; trained experiments can run on Colab | Local serialized artifacts; sklearn compatibility warning | Keep as baseline; compare LambdaMART/pairwise/listwise |
| Existing chronology rules + autoencoder | Deterministic temporal features plus 5-feature reconstruction autoencoder | Employment chronology review | Existing artifacts; provenance incomplete | Very CPU-friendly | Local artifact provenance must be recovered | Keep as transparent baseline; do not interpret as fraud probability |
| `cross-encoder/nli-deberta-v3-base` | DeBERTa-v3-base cross-encoder; model card lists ~0.2B params and Apache-2.0 | Entailment/contradiction/neutral | Fine-tune on claim pairs after domain annotation; pretrained model trained on SNLI/MultiNLI | Local CPU feasible for low volume, expensive for pairwise scans; Colab GPU feasible | Apache-2.0 model card | Best first NLI transfer candidate; require domain calibration and unknown/abstain |
| `microsoft/deberta-v3-base` | DeBERTa-v3 base; model card reports 86M backbone plus ~98M embedding parameters (~184M total) | Domain NLI, requirement/claim classification | Fine-tuning on project labels | CPU possible but slower; Colab GPU preferred | MIT model card | Flexible base for multitask experiments; not a drop-in contradiction detector |
| `intfloat/e5-base-v2` | BERT-style bi-encoder; model card lists 0.1B params and MIT license | Resume/JD retrieval and semantic similarity | Contrastive fine-tuning with positive/hard-negative pairs | CPU feasible in batches; Colab GPU useful for fine-tuning | MIT | Candidate embedding baseline; compare against existing SBERT, do not assume superiority |
| `BAAI/bge-base-en-v1.5` | 768-dimensional embedding model; official card reports MIT and 512-token sequence length | Retrieval and candidate/job similarity | Domain fine-tuning optional; query instructions must be consistent | CPU feasible but adds ~GB-scale artifact; Colab GPU useful | MIT | Strong retrieval ablation candidate; measure document-length truncation |
| `answerdotai/ModernBERT-base` | 22-layer, 149M-parameter encoder with native context up to 8,192; Apache-2.0 card | Long-resume encoding, NER, claim classification | Fine-tuning needed for each task | Long context increases CPU/RAM; Colab GPU preferred | Apache-2.0 | Research candidate for long documents only after chunking baseline; not an early dependency |
| `cross-encoder/ms-marco-MiniLM-L6-v2` | Compact MiniLM cross-encoder; model card lists Apache-2.0 | General passage reranking | Fine-tune on resume/JD relevance | CPU-friendly reranking candidate | Apache-2.0 | Efficient ranking baseline; domain mismatch and license/provenance still need review |
| LambdaMART/XGBoost ranker | Gradient-boosted trees with grouped-query ranking objectives | Structured evidence reranking | Graded labels or reliable pair/click judgments; qid groups | CPU-friendly training/inference; Colab optional | XGBoost software license; verify version | High-value interpretable baseline before larger neural rankers |
| Pairwise RankNet/ListNet family | Neural pairwise/listwise ranking objective | Job-level candidate ordering | Multiple candidate judgments per job, not just independent labels | GPU helps training; CPU inference depends on encoder | Depends on implementation/base model | Use only when job-group labels are sufficient |
| Isolation Forest / autoencoder / robust statistics | Unsupervised or semi-supervised anomaly models | Weak integrity signals | Clean-history baseline and carefully designed anomaly cases | CPU-friendly | Library/model-specific | Keep as supplementary signals with OOD and false-positive evaluation |

## Interpretation of published model-card metrics

The NLI DeBERTa cross-encoder card reports 92.38 accuracy on SNLI test and
90.04 on MNLI mismatched; these are the model publisher's benchmark results,
not CV Analyzer results. The E5 and BGE cards report MTEB/embedding metadata;
those are not resume-job metrics. These values are useful for candidate
selection, not evidence of deployment quality.

Sources: [NLI DeBERTa model card](https://huggingface.co/cross-encoder/nli-deberta-v3-base),
[DeBERTa-v3 base card](https://huggingface.co/microsoft/deberta-v3-base), [E5
base v2 card](https://huggingface.co/intfloat/e5-base-v2), [BGE base v1.5
card](https://huggingface.co/BAAI/bge-base-en-v1.5), [ModernBERT card](https://huggingface.co/answerdotai/ModernBERT-base),
[MiniLM cross-encoder card](https://huggingface.co/cross-encoder/ms-marco-MiniLM-L6-v2).

## Recommended selection

1. Freeze the current local stack as the baseline.
2. Use XGBoost/LambdaMART as the first ranking ablation because it is cheap,
   interpretable, and handles structured evidence features.
3. Use `cross-encoder/nli-deberta-v3-base` for a small claim-pair NLI pilot
   after labels and licenses are ready.
4. Compare E5/BGE retrieval only against the existing fine-tuned SBERT on a
   locked recruitment benchmark.
5. Defer ModernBERT and larger DeBERTa variants until long-context errors are
   measured and the memory budget is approved.
6. Keep anomaly models separate from screening relevance and never use their
   outputs as automatic penalties.
