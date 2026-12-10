# Advanced Screening Architecture Completion V2

## Scope

Phase 14D-2 completed the missing research-only screening experiments around
the Phase 14D engine. No backend/frontend/API/database integration was done,
`MODEL_REGISTRY.json` was not modified, and the original 71 artifacts remain
immutable.

## Actual local execution

Hardware at the run: Python 3.13.2, 22 logical CPUs, approximately 2.89 GB
available RAM before semantic comparison, no verified GPU, and approximately
562 GB free disk. SBERT artifacts are approximately 92 MB each; the BERT
matching checkpoints are approximately 439 MB each. Models were loaded
sequentially with CPU inference, small batches, disk embedding caches, and
garbage collection.

All four eligible matching models executed locally and offline on a grouped
representative sample of 61 validation and 63 test pairs across eight job
groups. Frozen and fine-tuned SBERT both generated 384-dimensional embeddings;
FAISS `IndexFlatIP` retrieval executed for both. Original and contextual BERT
cross-encoders also loaded and inferred successfully. These are sample-based
synthetic results, not full-benchmark or real-world accuracy.

The existing neural ranking engine loaded and ran on one eight-candidate job
group. All outputs were `evidence_review` and no experimental rank positions
were assigned, which is the expected abstention behavior for unresolved
requirements.

## Structured intelligence

The research adapter now preserves explicit employment intervals, merges only
adjacent intervals with the same known company, keeps current/unknown dates
uncertain, supports education/certification/project null semantics, and reads
local O*NET related-occupation context. Existing constrained BERT NER,
contextual skill possession and rule-based requirement classification were
executed on a fictional example with valid evidence offsets. The adapter does
not infer employment relationships from proximity.

## Remaining gates

Independent human-labelled data, full-benchmark semantic evaluation,
fine-grained hard-negative annotations, pairwise/listwise ranking, real-world
calibration and fairness evaluation remain unresolved. No result supports
automatic rejection or a hiring-probability interpretation.

