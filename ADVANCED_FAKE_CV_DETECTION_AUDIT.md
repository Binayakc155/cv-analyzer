# Advanced Fake CV and Inconsistency Detection Audit

## Scope and interpretation

This is a source-and-evidence audit of the local Phase 12H implementation. It
does not train, modify, or introduce a fraud classifier. The system detects
selected inconsistencies and anomalies for human review. It does not establish
that a resume is fake, that a person is dishonest, or that an employment claim
is false.

Three different concepts must remain separate:

1. **Observed inconsistency:** a parsed claim conflicts with another parsed
   value, such as a reversed date range or a duration mismatch.
2. **Uncertain anomaly:** a model or parser identifies an unusual pattern that
   may be caused by extraction error, approximation, formatting, or an unusual
   but legitimate history.
3. **Externally verified fact:** an authorized and lawful external source
   confirms or contradicts a claim. The current project does not perform this
   verification.

## What is implemented

### Rule-based chronology validation

`app/services/anomaly_service.py` prepares conservative employment records from
NER entities and nearby date expressions. `app/services/employment_record_service.py`
explicitly labels company/date/designation relationships as ambiguous or
model-assisted and keeps source evidence and offsets for review. A resume-wide
experience claim is retained separately when no company record is available.

The local detector accepts exact year values and computes:

- actual duration (`end - start`);
- claimed years;
- duration difference and absolute difference;
- reversed-date indicator.

Rule findings include `reversed_dates`, `negative_claim`, and
`duration_mismatch`. Missing, non-finite, approximate, or invalid values produce
`insufficient_data` or `invalid_input`, not an invented conclusion.

### Experimental autoencoder

`models/anomaly_final_v1/inference.py` loads a local autoencoder with the five
features above, a saved scaler, and a saved reconstruction threshold. It is
supplementary to the rule engine. Its output is an experimental reconstruction
anomaly flag; it is not a fraud probability and is not independently calibrated
as a truthfulness score.

### API and authorization controls

The service returns rule and experimental results separately, preserves model
disagreement, emits review-required language, and stores provenance/timing. The
API restricts analysis history to the candidate and requires an active
application relationship for employer access. Withdrawal removes the active
sharing basis. No anomaly flag is used as a ranking penalty or automatic
rejection signal.

## Current capability classification

| Detection capability | Status | Actual evidence | Limitation |
|---|---|---|---|
| Reversed employment dates | Implemented | Exact-year rule in `ChronologyDetector` | Only when dates are correctly extracted and linked |
| Claimed-vs-calculated duration mismatch | Implemented | Difference rule and five-feature autoencoder input | Approximate dates and relationship errors can create false positives |
| Missing/invalid chronology evidence | Implemented conservatively | `insufficient_data`, `invalid_input`, and `insufficient_evidence` statuses | A missing result is not evidence of a false claim |
| Employment entity/date association | Partially implemented | Nearby-date heuristic and ordered company/designation lists | It does not infer a reliable employment graph |
| Experimental numerical anomaly scoring | Implemented experimentally | Local autoencoder reconstruction error and threshold | No real-world calibration, provenance of training data, or independent validation is available locally |
| Semantic contradiction detection | Unimplemented | No NLI/claim contradiction module found in inspected source | Contradictions across sections are not systematically compared |
| Cross-section consistency graph | Unimplemented | No claim-linking graph for dates, roles, degrees, skills, projects, or certifications | Current records are limited to conservative employment preparation |
| Technology timeline validation | Unimplemented | No technology release/availability knowledge base or temporal constraint engine found | The system does not check whether a claimed technology timeline is plausible |
| Duplicate content detection | Unimplemented | No resume-to-resume or section-level duplicate detector found | Reused template language is not distinguished from deceptive copying |
| Keyword stuffing detection | Unimplemented | No density, repetition, section-placement, or semantic stuffing model found | Skill mentions can be numerous without being ranked as suspicious |
| Document integrity/forensics | Unimplemented | Parsing validates format/text limits but does not inspect authorship, PDF metadata, edits, fonts, or image manipulation | Authenticity requires specialized forensic evidence and chain of custody |
| External employment/credential verification | Unimplemented | No external connectors or verification workflow found | Verification must be lawful, consented, and separate from model anomaly evidence |
| Fraud classification/probability | Intentionally not implemented | API language explicitly says observations are not fraud proof | This boundary must remain permanent unless governance and evidence change materially |

## False-positive and false-negative risks

### False positives

- Month/year rounding, current employment, overlapping jobs, contract work,
  internships, consulting, career breaks, and concurrent study can make a
  legitimate timeline look inconsistent.
- NER can attach a date to the wrong company, designation, or section because
  employment relationships are not inferred.
- A claimed duration may use a different convention from exact calendar-year
  subtraction.
- Resume editing, localization, formatting, or OCR-like extraction errors can
  change the inputs before anomaly scoring.
- A reconstruction threshold trained on a narrow or synthetic distribution may
  flag legitimate but uncommon histories.
- Repeated template text or common skill lists are not evidence of fabrication.

### False negatives

- Semantically contradictory statements can pass because no claim-level NLI
  comparison exists.
- Dates omitted or generalized to years can hide contradictions.
- Contradictions between the summary, employment section, projects, education,
  and certifications are not linked comprehensively.
- Plausible but fabricated employers, projects, skills, or credentials are not
  externally checked.
- Duplicate or keyword-stuffed content is not currently scored.
- A sophisticated falsification that remains internally consistent is outside
  the current detector's evidence.

## Evidence and evaluation audit

The Phase 12H report records a passed offline rule/autoencoder smoke test,
conservative `insufficient_evidence` handling, PostgreSQL persistence, employer
authorization denial without active sharing, and 23/23 historical tests passed.
The runtime report records a local CPU example and a scikit-learn serialization
warning for a scaler created under 1.6.1 and loaded under 1.8.0.

These results verify wiring and conservative states. They do not measure fraud
detection precision, recall, false-positive rate, calibration, subgroup error,
or external verification accuracy. No labeled real-world fake-CV dataset,
annotation protocol, data license, or leakage-safe split is documented in this
workspace. The autoencoder's training population and threshold provenance are
therefore unverified locally.

## Recommended detection architecture

The appropriate target is a claim-centric, evidence-preserving review system:

1. Parse claims and relations with offsets and provenance.
2. Normalize dates, organizations, credentials, technologies, and durations
   while preserving uncertainty and source text.
3. Run deterministic validators for high-precision contradictions.
4. Run semantic NLI only on explicitly linked claim pairs and allow unknown/
   abstain outcomes.
5. Use temporal and knowledge-graph constraints as plausibility checks, never as
   proof of dishonesty.
6. Add duplicate/content and document-integrity signals as separate evidence
   channels.
7. Aggregate signals into a review queue with reason codes, confidence only when
   calibrated, and no fraud label or automatic hiring action.

## Prioritized improvement opportunities

| Priority | Approach | Benefit | Dataset/labels | Compute and complexity | Reuse | Evaluation and risks |
|---|---|---|---|---|---|---|
| P0 | Claim/relation annotation and provenance ledger | Enables reproducible contradiction and timeline testing | Consent/lawful resumes with claim spans, relations, dates, source sections, and adjudicated uncertainty | High annotation/governance work; CPU baselines feasible | Existing NER offsets, employment records, review API | Claim precision/recall and adjudicator agreement; privacy and label subjectivity are central risks |
| P0 | Rule coverage and date normalization suite | Raises precision for transparent chronology checks | Synthetic edge cases plus adjudicated examples for month/year/current/overlap/breaks | Low-medium | Existing chronology detector and tests | Per-rule precision, abstention, and false positives by case type; never infer fraud |
| P1 | Cross-section claim graph | Finds contradictions among summary, experience, projects, education, and certifications | Relation/link labels and section-aware evidence | Medium-high; graph construction and relation extraction | Existing 14-category NER and evidence offsets | Link F1, contradiction recall, abstention; wrong links can create cascaded errors |
| P1 | NLI for claim pairs | Detects entailment, contradiction, and unknown beyond keyword rules | Paired claim dataset with contradiction/entailment/unknown labels | Medium-high; local transformer inference; GPU useful for fine-tuning | Existing local Transformers stack and review semantics | Macro-F1, calibration, abstention precision; NLI is not truth verification |
| P1 | Temporal technology plausibility graph | Flags impossible or uncertain technology timelines for review | Version/release knowledge base with licensing and date provenance | Medium; knowledge curation more difficult than inference | Existing dates/skills/taxonomy | Recall on adjudicated cases and coverage; technology availability is not proof of authorship |
| P2 | Duplicate and template similarity analysis | Separates common templates from suspicious reuse | Resume section pairs, template families, source provenance | Low-medium with SBERT/MinHash; avoid external data leakage | Existing SBERT and FAISS | Pair classification, threshold stability; plagiarism-like claims need careful language |
| P2 | Keyword stuffing and evidence-density signals | Identifies repeated or context-free mentions for review | Annotated natural/stuffed resumes, section/term counts | Low-medium; CPU feasible | Existing taxonomy, offsets, context status | Precision at review budget, subgroup stress tests; dense genuine technical resumes are a risk |
| P2 | Document integrity metadata and parser signals | Captures file-level irregularities separately from content claims | Controlled generated documents and lawful forensic fixtures | Medium; format-specific tooling and isolation | Existing upload metadata/hash/parser limits | Detection precision and reproducibility; metadata is weak evidence and may be stripped |
| P3 | Hybrid anomaly ensemble | Combines rules, NLI, graph and autoencoder evidence while preserving channels | Multi-label review annotations and adjudication | High; calibration and missingness handling | Existing autoencoder becomes one supplementary channel | Precision/recall at fixed human-review budget, calibration, ablation; aggregation can hide disagreement |
| P3 | External verification workflow | Separates actual verification from model suspicion | Consent, authoritative credential/employer sources, audit and retention policy | High governance/security; connectors are not part of this phase | Existing authorization/audit/report boundaries | Verification coverage, error handling, consent, and auditability; never silently scrape or expose private data |

## Required evaluation design

Before any advanced detector is trained:

- Define unit of evaluation: claim, relation, document, or review case.
- Use person/document/source-disjoint train, validation, and test splits.
- Keep synthetic adversarial examples separate from naturally occurring data.
- Report precision, recall, F1, AUCPR where meaningful, false-positive rate at a
  fixed review budget, abstention rate, calibration, and error categories.
- Include benign edge cases: concurrent employment, contracting, internships,
  study, career breaks, title changes, approximate dates, and template reuse.
- Perform subgroup and language/style robustness checks only with lawful,
  minimized, consented data or carefully designed counterfactuals.
- Require two-person or adjudicated review for high-impact labels and preserve
  disagreement rather than forcing a binary outcome.
- Never turn a model anomaly score into a fraud probability without validated,
  representative, calibrated evidence; in this project it should remain a
  review-priority signal.

## Current decision

The existing detector is suitable as a conservative chronology-review prototype.
It is not a fake-CV classifier. The highest-value next work is a provenance-safe
claim/relation benchmark and transparent rule coverage, followed by selectively
evaluated NLI and temporal graph components. No production fraud claim or
automatic hiring action is justified by the current evidence.
