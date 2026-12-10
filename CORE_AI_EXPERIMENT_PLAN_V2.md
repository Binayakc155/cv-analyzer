# Core AI Experiment Plan V2

## Status

This plan is not an execution authorization. Phase 14B performed no training,
dependency installation, model download, or artifact change.

## Experiment governance

Every experiment must record:

- dataset and source revision, license, consent/provenance, and SHA-256;
- candidate/document/person/job/source-disjoint split manifest;
- code revision, package versions, Python/PyTorch/Transformers versions;
- hardware, device, seed, sequence length, batch size, truncation policy,
  optimizer, learning rate, epochs, early stopping, and checkpoint hash;
- metrics, confidence intervals where feasible, calibration, abstention,
  memory/latency, warnings, failed quality gates, and error samples;
- whether the result is synthetic, held-out, external, or runtime integration
  evidence.

No model can be selected from test-set performance alone. Original checkpoints
remain immutable and every new checkpoint uses a new versioned directory.

## Work package 0: recover and approve evidence

**Objective:** resolve the current provenance blocker.

Tasks:

1. Restore read-only access to `G:\My Drive\CV_Analyzer`.
2. Inventory notebooks, manifests, data cards, licenses, annotations, splits,
   configurations, and original evaluation outputs.
3. Hash metadata and record source paths without copying large data.
4. Reconcile local models with training configs and declared dependencies.

Gate: no missing license/consent/provenance item for the proposed dataset.

## Work package 1: benchmark and annotation pilot

Create a small pilot before training:

- 200-500 fictional or lawfully licensed resume/JD documents;
- 1,000-3,000 claim pairs and requirement clauses;
- 2+ annotators plus adjudication for high-impact labels;
- spans, canonical IDs, relation edges, requirement priority,
  entailment/contradiction/unknown, relevance grade, anomaly reason, and
  abstention/uncertainty;
- benign cases: concurrent employment, consulting, internships, career gaps,
  title changes, approximate dates, dense genuine skills, and templates.

Measure inter-annotator agreement and label distributions. Lock the test set
before model selection.

## Work package 2: screening baselines

### S2.1 Existing baseline

Run current pipeline without modification:

- NER/entity exact-span metrics;
- skill canonicalization precision/recall;
- requirement priority macro-F1 and unknown recall;
- matching classification macro-F1 and calibration;
- score component coverage and null handling;
- retrieval Recall@K;
- ranker NDCG@K, MRR, Recall@K, and pairwise accuracy.

### S2.2 Structured feature baseline

Add only offline feature extraction in an experiment workspace:

- experience duration/recency/title relation;
- education/certification/project relations;
- evidence type and uncertainty;
- skill status and requirement priority;
- semantic similarity and model disagreement.

Train Logistic Regression, Random Forest, and XGBoost/LambdaMART baselines. Use
job-group query IDs and graded relevance. Compare against the existing pointwise
ranker with ablations.

### S2.3 Dense retrieval and reranking

Compare existing SBERT, E5-base-v2, and BGE-base-en-v1.5 under identical
preprocessing and query/document splits. Add a compact cross-encoder reranker
only after retrieval recall is measured. Use hard negatives from within the
training partition only.

Gate: improvement must be statistically/ practically meaningful on locked data
without worsening review coverage, subgroup robustness, or missingness behavior.

## Work package 3: experience and qualification

Evaluate structured relation extraction before training a larger model:

- rule/heuristic relation baseline;
- token-pair or span-pair classifier;
- DeBERTa-v3-base relation classifier if labels justify it.

Metrics: entity/relation precision, recall, macro-F1, exact relation match,
calibration, and abstention. Analyze false links by date/company/title,
prestige/institution proxy, and document layout.

## Work package 4: contradiction and integrity

### I4.1 Chronology baseline

Create a rule matrix for date precision, current roles, overlap, contract work,
career gaps, negative durations, and claimed duration conventions. Report
precision and false-positive rate at a fixed review budget.

### I4.2 NLI transfer

Start with `cross-encoder/nli-deberta-v3-base` and compare the frozen model with
domain fine-tuning on project claim pairs. Pretrain/transfer data may include
SNLI, MultiNLI, and ANLI, but the project benchmark remains primary.

Metrics: contradiction/entailment/unknown macro-F1, precision, recall,
calibration, abstention precision, and robustness to negation/paraphrase.

### I4.3 Long-document and graph reasoning

Use ContraDoc-style claim pairing and section-aware graph candidates. Compare
local pairwise NLI with document-level aggregation. Do not run all-pairs NLI.

Metrics: claim-pair recall, false-positive rate on legitimate histories, graph
link F1, reason-code agreement, and reviewer usefulness.

### I4.4 Weak integrity signals

Evaluate duplicate/template similarity, keyword density, parser metadata,
document structure, and AI-authorship as separate binary/multilabel signals.
Use the 420-resume AI-authorship corpus only if its terms are approved; do not
label AI assistance as fraud.

## Work package 5: fairness and privacy

Run paired counterfactual tests on name, gender-associated, race-associated,
education, institution, address, formatting, and non-demographic paraphrase
changes. Where lawful and approved, evaluate JobFair/PopResume-style metrics.

Report:

- score/rank deltas and top-K membership changes;
- subgroup TPR/FPR/precision gaps where labels permit;
- exposure and retrieval disparity;
- calibration by subgroup;
- sensitivity to document length and formatting;
- privacy leakage and unnecessary attribute dependence.

No fairness claim is valid from a single aggregate metric.

## Work package 6: CPU and Colab measurements

### Local CPU

- batch size 1 and realistic small batches;
- p50/p95 cold and warm latency;
- peak RSS per pipeline stage;
- maximum safe concurrent jobs;
- truncation/long-document behavior;
- model cache eviction and offline loading.

### Colab GPU

- fine-tune only approved candidates on approved data;
- record GPU model, VRAM, wall time, seed, checkpoint size, and cost/time;
- compare FP32/FP16/BF16 only where numerically safe;
- export a frozen artifact without overwriting the original.

No large model or dataset download is part of this plan.

## Model selection criteria

Select a candidate only if it meets all applicable criteria:

1. licensed/provenance-safe data and model;
2. better locked-set quality than baseline;
3. acceptable false positives on benign integrity cases;
4. calibrated or explicitly abstaining uncertainty;
5. no material fairness/robustness regression;
6. explainable evidence and reproducible provenance;
7. CPU/memory budget suitable for local deployment or an approved worker;
8. no dependence on paid external AI APIs;
9. unchanged privacy, authorization, and human-review controls.

## Proposed experiment order

| Order | Experiment | Expected value | Dependency |
|---|---|---|---|
| 1 | Recover Drive evidence and licenses | Removes foundational uncertainty | Drive access |
| 2 | Annotation pilot and locked split | Makes metrics meaningful | Approved data governance |
| 3 | Current baseline evaluation | Establishes fair comparison | Annotation pilot |
| 4 | Rule chronology/error suite | Low-cost false-positive reduction | Benign edge cases |
| 5 | LambdaMART structured ranker | Strong interpretable ranking baseline | Job-group relevance labels |
| 6 | NLI claim-pair pilot | Semantic contradiction coverage | Claim-pair labels |
| 7 | Retrieval/hard-negative ablation | Tests dense matching gains | Candidate/job corpus |
| 8 | Relation graph and qualification views | Enables experience/education/project reasoning | Relation labels |
| 9 | Fairness/robustness evaluation | Detects harmful changes | Locked models and counterfactual suite |
| 10 | Integration pilot | Measures real local runtime behavior | Selected candidate and all gates |

## Stop conditions

Stop and report if: dataset provenance is unclear; license conflicts with use;
identity-linked or private data appears without approval; test leakage is found;
false positives exceed the agreed review budget; a model cannot abstain on
unknown evidence; fairness regressions appear; or an output would be used for
automatic rejection or fraud accusation.
