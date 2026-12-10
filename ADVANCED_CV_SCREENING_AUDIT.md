# Advanced CV Screening Audit

## Scope and method

This Phase 14A audit is read-only and is based on source inspection of the local
screening services and model modules, the saved model configurations, the model
registry, and the existing verification reports. It does not retrain models,
change artifacts, install dependencies, or change API/UI behavior. The audit
date is 2026-12-09.

The repository contains an integrated research prototype, not a validated
employment decision system. Historical runtime verification used offline local
artifacts and fictional short examples. Passing those checks proves that the
local interfaces can load and execute; it does not prove accuracy, calibration,
fairness, generalization, or hiring suitability.

## Current capability classification

| Capability | Status | Evidence from implementation | Important boundary |
|---|---|---|---|
| PDF, DOCX and TXT text parsing | Implemented | `models/ner_pipeline_v1/pipeline.py` uses PyPDF/python-docx and rejects empty extracted text | OCR is deferred; parser isolation and antivirus scanning remain production requirements |
| Resume entity extraction | Implemented as a prototype | BERT token classification with constrained BIO Viterbi decoding, overlapping windows, offsets, and regex email/phone extraction | The source explicitly warns that education/employment relationships are not inferred and real-resume contextual quality is unverified |
| Skill taxonomy and normalization | Implemented as a prototype | Curated local parquet taxonomy/aliases, contextual extraction, optional NER augmentation, overlap handling, and evidence offsets | Unknown/ambiguous terms remain review candidates; taxonomy coverage and licensing provenance are not fully documented locally |
| Skill possession status | Partially implemented | Rule/context logic returns applied, experienced, familiar, aspirational, negated, or unspecified | Scope is pattern-based and explicitly not a full linguistic scope parser; claims are not verified competencies |
| JD requirement classification | Partially implemented | Local clause rules classify mandatory, preferred, optional, not-required, or unspecified; a contextual BERT classifier is also loaded in ranking | Negation and clause scope remain brittle; disagreement becomes review rather than a learned calibrated decision |
| Resume-JD semantic matching | Implemented as a prototype | Original and contextual BERT sequence classifiers plus frozen SBERT cosine similarity | Softmax values and semantic similarity are not calibrated probabilities; model disagreement requires review |
| Weighted match score | Implemented as a prototype | `matching_score_v1/scoring.py` preserves configured feature weights, null unavailable values, and available-weight renormalization | Experience, education, and certification features are currently `None` in the score implementation; no composite is a hiring probability |
| Candidate retrieval | Implemented as a prototype | Fine-tuned SBERT embeddings and FAISS `IndexFlatIP` retrieval | Retrieval quality is not established on a representative, licensed benchmark; semantic embeddings retain privacy and bias risks |
| Candidate ranking | Implemented as a prototype | Neural pointwise ranker, synthetic calibrator, bounded top-k, and abstention states | Pointwise training is weaker than listwise/pairwise ranking for ordering; calibrated output is explicitly synthetic and not a hiring probability |
| Experience relevance | Partially implemented | NER extracts `EXPERIENCE`; conservative employment records associate nearby dates and company/designation evidence | No robust role-to-role relevance model, chronology graph, seniority normalization, duration uncertainty model, or verified employer evidence |
| Education matching | Partially implemented | NER label and extraction fields exist | No structured degree level, field, institution, accreditation, date, or JD qualification matcher is implemented in the inspected screening path |
| Certification matching | Partially implemented | NER label and feature extraction fields exist | No issuer, validity/expiry, credential identity, or verification workflow is implemented in the score path |
| Project relevance | Partially implemented | NER supports `PROJECT`; raw project evidence can be extracted | No project-to-JD semantic relevance, outcome/impact normalization, role attribution, or evidence quality model is integrated into ranking |
| Explainability | Partially implemented | Evidence spans, matched IDs, unconfirmed requirements, feature breakdowns, provenance, and review flags are persisted | These are evidence-oriented outputs, not causal explanations or SHAP/LIME explanations |
| Fairness and calibration | Unimplemented as a validated capability | The code preserves review states and avoids demographic ranking fields | No subgroup benchmark, calibration study, disparate-impact analysis, or bias stress test is available locally |

## Actual architecture inspected

### Extraction and skills

`ResumeExtractor` tokenizes text, applies a local BERT token classifier, averages
logits across overlapping windows, decodes constrained BIO transitions, and
merges regex contact spans. The saved NER configuration contains 14 entity
categories: NAME, EMAIL, PHONE, LOCATION, DEGREE, UNIVERSITY, COMPANY,
DESIGNATION, EXPERIENCE, SKILL, CERTIFICATION, PROJECT, LANGUAGE, and DATE.
The implementation retains character offsets and source labels. It does not
infer relationships such as which degree belongs to which institution or which
dates belong to which employer.

The skill engine combines a curated taxonomy/alias normalizer with contextual
rules and optional NER spans. It validates offsets against the original text,
preserves review candidates and rejected/suppressed terms, and groups evidence
by canonical skill ID. It marks positive resume claims only for applied,
experienced, or familiar statuses without treating them as independently
verified competence.

### Requirement understanding and matching

The JD rule classifier examines a clause around a skill mention and uses lexical
patterns for requirement priority. The contextual BERT classifier is used in
the ranking engine when the marked clause fits its local input window. Ambiguous
or contradictory evidence is represented as `review`, `unspecified`, or an
evidence-review state.

The matching service executes the skill engine for both texts, classifies JD
requirements, computes normalized frozen-SBERT cosine similarity, and runs the
original and contextual BERT classifiers. The output preserves mandatory and
preferred coverage, model disagreement, matched skill IDs, unconfirmed
requirements, provenance, timing, and human-review flags.

### Score and rank

The selected score configuration has weights for mandatory, preferred, context,
semantic, experience, education, and certification. In the actual score
function, mandatory/preferred coverage and context/semantic values can be
populated, while experience, education, and certification are currently
explicitly unavailable. The score renormalizes over available features and
returns `available_weight`; this is a useful integrity behavior but does not
repair missing evidence.

The ranking engine retrieves candidates using fine-tuned SBERT and FAISS, then
uses features for known requirement fractions, positive/mixed evidence,
semantic similarity, and review counts. It only assigns an experimental rank
when requirements and evidence are sufficiently complete. Otherwise it
preserves `evidence_review` or `not_reranked`. The pointwise ranker and
synthetic calibrator are not production hiring models.

## Evidence and evaluation audit

The local registry records 13/13 offline CPU runtime cases passed, including
parsing/NER, skills, both BERT matchers, both SBERT encoders, JD classification,
scoring, ranking, inconsistency detection, recommendation, skill gap, and
learning development. The runtime report records Python 3.13.2, CPU execution,
offline Hugging Face flags, and fictional short resume/JD examples.

The historical Phase 12F report records a 276-skill/306-alias local taxonomy and
18 passing tests. The Phase 12G report records 19 passing tests and preserved
score/ranking behavior. The later acceptance evidence records a 40-test backend
baseline and browser workflows against fictional isolated test data. These are
integration evidence, not independent model evaluation datasets.

The skill-gap report is the only inspected report that includes explicit
synthetic quality figures: extraction precision 1.0, extraction recall 0.9625,
requirement-priority accuracy 0.760417, result accuracy 0.785417, macro-F1
0.799404, and joint decision accuracy 0.7375. Its quality gates are recorded as
failed. Those figures must not be transferred to screening or ranking claims.

No local training manifests, annotation guidelines, dataset cards, split files,
original evaluation reference outputs, or complete dataset licenses were found
in the inspected workspace. The source research project in Google Drive is not
being accessed by this audit. Training-data identity, consent, demographic
composition, label provenance, licensing, and leakage controls therefore remain
unverified rather than being inferred.

## Main screening weaknesses

1. **Qualification evidence is too shallow.** Skills are canonicalized, but
   proficiency, recency, scope, outcomes, and role context are not robustly
   modeled. A mention can be evidence without being proof of competence.
2. **Experience relationships are conservative but under-modeled.** Nearby dates
   and ordered entity lists are not a reliable employment graph. Company,
   designation, projects, dates, and duration need claim-level linkage and
   uncertainty.
3. **Education and certification are extraction labels, not qualification
   verification.** Degree level/field, institution, issuer, expiry, and JD
   equivalence are absent from the score path.
4. **Project relevance is not a first-class ranking feature.** The system can
   extract project spans but does not assess role, contribution, outcome,
   complexity, or relation to a job requirement.
5. **Requirement context is lexical and window-limited.** Coordinated clauses,
   long-range negation, conditional requirements, and section semantics can be
   misread. The code intentionally abstains in several cases, but abstention
   reduces coverage.
6. **Ranking objective and calibration are limited.** A pointwise ranker does not
   directly optimize candidate ordering, and a synthetic calibrator is not a
   real-world probability model.
7. **Evaluation and fairness evidence are insufficient.** There is no verified
   representative benchmark, subgroup analysis, robustness suite, or calibration
   report for the screening stack.
8. **Semantic models can encode bias and privacy risk.** Raw resume text and
   embeddings may carry protected-attribute proxies even when demographic fields
   are not explicit ranking features.
9. **Operational capacity is constrained.** Historical local measurements show
   large cold-load RSS for matching, ranking, and skill-gap workflows. Per-process
   semaphores serialize heavy inference; production queue/worker limits remain
   necessary.

## Prioritized improvement opportunities

| Priority | Approach | Benefit | Data requirement | Compute/research cost | Reuse | Evaluation and risk |
|---|---|---|---|---|---|---|
| P0 | Claim-level benchmark and annotation schema | Makes every later gain measurable and auditable | Licensed or synthetic-but-realistic resumes/JDs with span, relation, priority, evidence, and abstention labels | High annotation design; modest CPU baseline, GPU helpful for repeated transformer runs | Existing offsets, review states, taxonomy and reports | Split by person/document/source; leakage and label subjectivity are major risks |
| P0 | Data provenance and licensing inventory | Establishes academic credibility and lawful reuse | Dataset cards, license texts, consent/usage terms, source hashes, train/dev/test manifests | Low engineering, high documentation discipline | Existing artifact audit and registry | Block training until provenance and split integrity are documented |
| P1 | Structured experience/qualification graph | Links roles, organizations, dates, projects, degrees, and certifications with uncertainty | Claim-level relation annotations and controlled vocabularies | Medium-high; rule baseline first, transformer relation extraction later | Existing NER entities, offsets, employment record service | Measure relation precision/recall and abstention; do not assume inferred links are facts |
| P1 | Experience relevance model | Distinguishes title similarity from responsibilities, outcomes, seniority, recency, and duration | Pairwise or graded relevance labels for resume-job evidence | Medium-high; cross-encoder or feature model | Existing SBERT, BERT matching, scoring contract | NDCG/MRR plus claim-level explanation audits; avoid rewarding prestige proxies |
| P1 | Requirement NLI and section-aware parsing | Handles negation, conditionals, conjunctions, and evidence entailment | Entailment/contradiction/unknown labels for JD clauses and resume claims | Medium-high; local NLI model or fine-tuning | Existing marked-target classifier and review state | Macro-F1, abstention precision, calibration; NLI errors can amplify false certainty |
| P1 | Pairwise/listwise learning-to-rank | Optimizes ordering and handles ties/abstentions better than pointwise prediction | Job-specific candidate preference judgments with rater guidance | High; GPU recommended for experiments, CPU for inference | Existing FAISS shortlist, feature builder, score provenance | NDCG@k, Recall@k, pairwise accuracy, subgroup gaps; no auto-rejection |
| P2 | Multi-view matching | Combines skills, experience, education, certifications, projects, and semantics without hiding missing evidence | Structured evidence labels and missingness semantics | Medium-high | Existing weighted score and null-aware fields | Compare ablations and available-weight behavior; keep null distinct from zero |
| P2 | Calibration and uncertainty | Separates confidence in extraction from correctness and supports human review routing | Repeated labels, adjudication, and representative validation set | Medium; calibration methods are inexpensive | Existing review flags and model disagreement | ECE/Brier/reliability curves and abstention utility; never call uncalibrated scores probabilities |
| P2 | Fairness and robustness evaluation | Finds subgroup and wording sensitivity before deployment | Lawful, consented, minimized demographic evaluation metadata or carefully designed counterfactuals | Medium-high governance and analysis cost | Existing ranking outputs and test harness | Equalized error/recall analysis where legally appropriate; privacy and proxy risks remain |
| P3 | Distillation/quantization and worker service | Reduces cold memory and improves throughput after quality is stable | No new labels; representative latency suite | Engineering/ops cost; quality regression risk | Existing lazy loader/semaphores | Measure p50/p95 latency, RSS, queue behavior and output drift |

## Research acceptance gates

No screening model should be promoted beyond research prototype status until the
project has: documented data licenses and provenance; fixed leakage-safe splits;
claim-level and candidate-level evaluation; uncertainty/abstention analysis;
subgroup and counterfactual robustness checks; reproducible training metadata;
and an explicit human-review operating procedure. Automatic candidate rejection,
unreviewed hiring probabilities, and use of anomaly signals as ranking penalties
remain out of scope.

## Current decision

Phase 14A identifies a strong reusable integration foundation, but not a basis
for claiming advanced screening accuracy. The next approved research work should
begin with data/evaluation governance and a structured evidence benchmark before
adding another model family.
