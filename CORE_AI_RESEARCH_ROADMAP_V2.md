# Core AI Research Roadmap V2

## Direction and freeze

Phase 14A temporarily freezes non-core product development. The two research
tracks are:

1. advanced, explainable CV screening and candidate ranking; and
2. advanced, explainable fake-CV, contradiction, and inconsistency review.

This document is a research plan, not an implementation authorization. No model
training, dependency installation, artifact modification, backend change, or
frontend change was performed in Phase 14A. Phase 14A itself is complete only as
an audit and planning phase; the next phase has not started.

## Evidence baseline

The existing system provides useful components to reuse: constrained BERT NER
with regex contacts and offsets; a curated skill taxonomy and contextual
normalization; rule/context skill possession; BERT and contextual BERT matching;
frozen and fine-tuned SBERT; FAISS retrieval; null-aware weighted scoring; a
neural pointwise ranker with abstention states; conservative chronology rules;
an experimental chronology autoencoder; and review-preserving APIs.

Historical local evidence includes 13/13 offline runtime smoke cases, feature
integration tests, PostgreSQL authorization/persistence tests, and fictional
browser workflows. It does not provide a licensed representative screening or
fake-CV benchmark. The recorded skill-gap synthetic quality gates failed, and
scikit-learn serialized artifacts have a cross-version compatibility warning.

## Non-negotiable research principles

- Preserve the original model artifacts and record immutable hashes.
- Do not train on private resumes without lawful consent, minimization, and
  approved retention/access controls.
- Document dataset identity, license, provenance, annotation instructions,
  version, splits, and leakage checks before training.
- Keep unknown, contradictory, unavailable, and abstained evidence distinct.
- Require human review for hiring-related outputs.
- Never automatically reject candidates.
- Never present a ranking, anomaly, score, or calibrated synthetic output as a
  hiring probability.
- Never present an inconsistency as proof of fraud or dishonesty.
- Evaluate quality and fairness before optimizing latency or adding model count.

## Roadmap workstreams

### W0 — Governance, provenance, and research contracts

**Goal:** make future claims auditable.

Deliverables:

- artifact and dataset inventory with license/consent status;
- claim, relation, requirement, relevance, contradiction, and abstention schema;
- data card and model card templates;
- immutable train/dev/test manifests and source/document/person grouping rules;
- review, appeal, retention, access, and deletion policy;
- reproducible configuration and seed manifest.

Exit gate: every proposed training/evaluation row has provenance and an approved
use basis; unknown licenses or leakage block training.

### W1 — Benchmark and error taxonomy

**Goal:** create a small, high-quality benchmark before adding models.

Screening labels should cover entity spans, canonical skills, skill status,
requirement priority, evidence entailment, qualification dimensions, pairwise or
graded relevance, ranking order, and abstention. Fake-CV labels should separate
rule observations, claim contradictions, uncertain anomalies, document signals,
and externally verified facts.

Include benign edge cases: career breaks, concurrent jobs, consulting,
internships, title changes, approximate dates, long documents, multilingual or
variant formatting where supported, legitimate dense skill lists, and common
templates.

Exit gate: person/document/source-disjoint splits, adjudicator agreement, class
coverage, and a locked test set. No model selection against the test set.

### W2 — Evidence and qualification representation

**Goal:** turn extracted spans into linked, uncertainty-aware claims.

Build a structured graph linking organizations, roles, dates, durations, skills,
projects, degrees, universities, certifications, issuers, and evidence spans.
Start with deterministic normalization and relation rules; add learned relation
extraction only after the rule baseline is measured.

Screening benefits: experience relevance, recency, seniority, project outcomes,
education equivalence, certification identity/expiry, and missingness semantics.

Fake-CV benefits: cross-section consistency and transparent chronology reasoning.

Exit gate: relation quality and abstention are measured separately from NER;
wrong associations never silently become facts.

### W3 — Semantic requirement and contradiction understanding

**Goal:** improve context handling without erasing uncertainty.

Evaluate local NLI/entailment models on marked resume-claim/JD-requirement pairs
and resume claim pairs. Use entailment, contradiction, and unknown labels. Keep
section context and scope boundaries. Add temporal NLI/constraint checks only
where dates and entities are linked with evidence.

Reuse the existing Transformers loader, marked-target pattern, evidence offsets,
review states, BERT matchers, and offline CPU execution. A model may abstain on
long or ambiguous clauses.

Exit gate: macro metrics, calibration, abstention precision, long-context error
analysis, and counterexamples are reported. NLI is not external truth
verification.

### W4 — Screening relevance and ranking

**Goal:** improve candidate ordering from evidence, not model quantity.

Implement experimental ablations in this order:

1. baseline current score and current pointwise ranker;
2. multi-view features for skill, experience, qualification, projects, and
   semantics with explicit missingness;
3. pairwise ranking for preference comparisons;
4. listwise ranking where sufficient job-specific labels exist;
5. reranking explanations tied to claim evidence and model disagreement.

Use FAISS only for retrieval/shortlisting; do not treat retrieval similarity as
qualification. Keep experimental rank, evidence-review, not-reranked, and
withdrawn states. Calibrate only against an appropriate, representative target;
otherwise expose raw score and uncertainty, not probability.

Exit gate: NDCG@k/MRR/Recall@k and pairwise metrics, ablations, subgroup/error
analysis, and human review agreement beat the baseline without increasing
unexplained missingness or proxy sensitivity.

### W5 — Fake-CV review signals

**Goal:** broaden review coverage while protecting against accusations.

Sequence:

1. expand chronology/date edge-case rules;
2. claim/relation graph consistency checks;
3. NLI contradiction/unknown model;
4. technology timeline plausibility knowledge base;
5. duplicate/template and keyword-density signals;
6. document integrity signals under isolated parsing;
7. optional hybrid ensemble preserving every channel and abstention.

The autoencoder remains a supplementary anomaly channel until its training
population, threshold, calibration, and out-of-distribution behavior are
documented. External verification is a separate consented workflow, not a model
prediction.

Exit gate: fixed human-review budget, false-positive analysis on benign edge
cases, claim-level precision/recall, abstention, subgroup robustness, and
adjudicated reason codes. No fraud label is emitted.

### W6 — Explainability, fairness, and human review

**Goal:** make decisions inspectable and contestable.

Provide claim-level evidence, offsets, source sections, model/rule provenance,
available score weights, disagreement, unavailable components, stale state,
review reason codes, and a correction/appeal path. Use counterfactual and
subgroup testing where lawful and appropriate. Separate model confidence from
truth probability and never show an uncalibrated softmax as verified confidence.

Exit gate: reviewers can reproduce why a signal appeared, what evidence is
missing, and how to contest it; sensitive content is minimized and authorized.

### W7 — Integration and performance hardening

**Goal:** integrate only validated components into the existing local architecture.

Keep lazy loading, CPU defaults, offline mode, bounded caches, and one-process
semaphores during research. Add worker/job-queue design only after measuring
peak RSS and queue behavior. Use regression contracts for API output, provenance,
null semantics, authorization, and review flags.

Exit gate: isolated PostgreSQL tests, offline inference tests, model checksums,
reproducible benchmark, security review, and explicit limitations. Production
readiness remains a separate future decision.

## Suggested phase sequence

| Phase | Focus | Exit evidence | No-go conditions |
|---|---|---|---|
| 14A | Deep technical audit | Capability audit, source trace, roadmap, machine-readable report | Any undocumented assumption presented as a result |
| 14B | W0/W1 governance and benchmark design | Approved schema, provenance inventory, locked split plan, annotation pilot | Missing license/consent, leakage, or unreviewed high-impact label policy |
| 14C | Evidence graph and chronology baseline | Relation/chronology baseline metrics and benign-case error report | Inferred relationships presented as facts |
| 14D | Requirement/claim NLI research | NLI/unknown/abstention metrics and error review | Uncalibrated contradiction outputs used for rejection/ranking |
| 14E | Relevance/ranking experiments | Ranking ablations, subgroup analysis, human-review comparison | No representative labels or worse fairness/abstention behavior |
| 14F | Fake-CV review signal expansion | Claim graph, duplicate/timeline/document signal evaluation | Fraud claims, external checks without consent, or uncontrolled false positives |
| 14G | Validated integration pilot | Offline/local integration, security and performance evidence | Production readiness or automatic decisions inferred from smoke tests |

These phase names are proposed only. No subsequent phase is started by this
document.

## Compute and experiment policy

The current CPU-first Windows environment is sufficient for rule baselines,
taxonomy work, small evaluation runs, and local inference regression. Repeated
transformer fine-tuning, NLI experiments, listwise ranker sweeps, and broad
hyperparameter searches will likely need a controlled GPU environment. GPU use
must not change artifact provenance or permit automatic external model downloads.

Every experiment should record package versions, hardware, seeds, data hashes,
model hash, runtime flags, peak memory, latency, metrics, warnings, and failed
quality gates. Large datasets/checkpoints require explicit approval before
transfer. Original artifacts remain immutable.

## Definition of success

Success is not “more models.” The core tracks should demonstrate:

- reproducible, licensed, leakage-safe evaluation;
- better claim and ranking quality than the current baseline on locked data;
- calibrated uncertainty or explicit abstention where evidence is inadequate;
- transparent evidence and model disagreement;
- acceptable false-positive behavior on benign histories;
- fairness/robustness analysis appropriate to the data and jurisdiction;
- unchanged authorization, privacy, human-review, and no-auto-rejection rules.

## Current decision

Phase 14A is audit/planning only. Non-core development remains frozen by request.
The recommended next action is to approve the governance and benchmark design
workstream, not to begin training or add another production-facing model.
