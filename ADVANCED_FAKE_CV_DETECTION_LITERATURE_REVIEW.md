# Advanced Fake CV and Inconsistency Detection Literature Review

## Scope and safety boundary

The research target is an evidence-preserving integrity review system. The
literature does not justify labeling a candidate fraudulent from a model score.
This review separates deterministic inconsistencies, semantic contradictions,
weak anomaly signals, AI-authorship signals, document integrity, and external
verification.

## Natural language inference and contradiction

### Foundational NLI resources

The Stanford Natural Language Inference Corpus (SNLI) contains approximately
570,000 English sentence pairs labeled entailment, contradiction, and neutral.
The official Stanford page identifies a CC BY-SA 4.0 license and notes that the
corpus includes Flickr30k-derived content. SNLI is useful for initializing NLI
experiments, but image-caption language is not a resume domain.

MultiNLI broadens NLI across genres and is a useful domain-shift benchmark. The
official repository is MIT-licensed, while the dataset's own provenance and
terms should be retained with any copy. ANLI adds human-and-model-in-the-loop
adversarial examples and is licensed CC BY-NC 4.0; it is valuable for stress
testing, but the non-commercial restriction must be preserved.

Sources: [Stanford SNLI](https://nlp.stanford.edu/projects/snli/), [MultiNLI
repository](https://github.com/nyu-mll/multiNLI), [Facebook ANLI repository](https://github.com/facebookresearch/anli/).

### Long-document self-contradiction

**ContraDoc: Understanding Self-Contradictions in Documents with Large Language
Models** (Li, Raheja, Kumar, NAACL 2024, peer-reviewed) introduces a human-
annotated long-document self-contradiction dataset across multiple domains,
document lengths, contradiction types, and appearance scopes. The paper reports
that even strong models remain unreliable on nuanced contradictions. This is a
strong methodological precedent for the project: first identify claim pairs and
their evidence, then classify contradiction/entailment/unknown, and retain
abstention.

Source: [ContraDoc](https://aclanthology.org/2024.naacl-long.362/).

### Evidence conflict and taxonomy

**ECON: On the Detection and Resolution of Evidence Conflicts** (Jiayang et al.,
EMNLP 2024, peer-reviewed) evaluates NLI and factual-consistency methods on
conflicting evidence. Its finding that weaker systems can have high precision
but low recall is relevant to a review queue: a high-precision rule should not
be interpreted as complete detection.

**Identifying Factual Inconsistencies in Summaries: Grounding LLM Inference via
Task Taxonomy** (Xu et al., Findings of EMNLP 2024, peer-reviewed) shows that a
task-specific inconsistency taxonomy can improve reasoning across domains. The
project should adopt explicit reason codes such as date conflict, duration
conflict, role conflict, credential conflict, and unsupported claim rather than
one “fake” label.

Sources: [ECON](https://aclanthology.org/2024.emnlp-main.447/), [task-taxonomy
paper](https://aclanthology.org/2024.findings-emnlp.857/).

### Conditional and annotator disagreement

**Conditional Natural Language Inference** (Kim, Rahimi, Allan, Findings of
EMNLP 2023, peer-reviewed) addresses contradictions that depend on conditions.
This maps to phrases such as “worked in X until 2020” versus “currently works in
X,” or skills qualified by project/role context. The project should preserve
conditions and use an unknown label when the context is incomplete.

**Investigating Reasons for Disagreement in Natural Language Inference** (Jiang
& de Marneffe, TACL 2022, peer-reviewed) identifies ambiguity and annotator bias
as sources of disagreement and proposes richer disagreement handling. This is
important for high-impact resume claims: adjudicated distributions can be more
honest than forced binary labels.

Sources: [Conditional NLI](https://aclanthology.org/2023.findings-emnlp.456/),
[NLI disagreement](https://aclanthology.org/2022.tacl-1.78/).

## Resume and AI-authorship integrity

**Corpus and Baselines for Distinguishing Authentic, AI-Generated, and
AI-Enhanced Resumes** (Loizidou et al., LREC-COLING 2026, peer-reviewed) presents
a balanced corpus of 420 resumes across five IT job descriptions, divided into
authentic, AI-enhanced, and AI-generated classes. It benchmarks linear models,
SVM, Random Forest, XGBoost, BERT, and Longformer with style features. The small,
single-sector corpus is useful as a pilot benchmark for AI-authorship signals,
not as evidence of deception or general fraud. AI assistance can be legitimate,
and authorship is distinct from factual correctness.

Source: [LREC-COLING 2026 corpus](https://aclanthology.org/2026.lrec-1.581/).

## Hiring manipulation and robustness

**Prompt Injection in Automated Résumé Screening with Large Language Models**
(Baxi et al., Findings of ACL 2026, peer-reviewed) studies strategically written
resume text intended to influence automated screening without adding
qualifications. The finding is relevant even though this project does not use an
external LLM: integrity testing should include adversarial wording, keyword
repetition, instruction-like text, and irrelevant self-promotion. These are
robustness cases, not proof that a real candidate is deceptive.

Source: [ACL 2026 prompt-injection study](https://aclanthology.org/2026.findings-acl.142/).

## Detection categories and recommended evidence

| Category | Appropriate method | Output meaning | Do not claim |
|---|---|---|---|
| Deterministic date/duration mismatch | Rules and normalized temporal values | A parsed claim pair is inconsistent under a stated convention | Fraud, dishonesty, or false employment |
| Semantic contradiction | Claim-pair NLI with entailment/contradiction/unknown | Textual claims conflict or are unresolved | External truth |
| Cross-section conflict | Entity/relation graph plus NLI | Two resume sections need review | Candidate intent |
| Technology timeline | Version/date knowledge base | Claimed timing appears implausible or unknown | Impossible authorship or fabrication |
| Duplicate/template similarity | MinHash/SBERT and provenance | Content is similar or reused | Plagiarism or fraud |
| Keyword stuffing | Density/context/section features | Mentions are repetitive or weakly supported | Fake qualifications |
| AI-generated/AI-enhanced writing | Style/content classifier | Writing style matches a training distribution | Factual inaccuracy or misconduct |
| Document integrity | File metadata/parser/visual signals | File has a technical irregularity | Authenticity or identity verification |
| External verification | Consent-based authoritative check | A source confirms/does not confirm a claim | Automated hiring decision |

## Research conclusions

- Use NLI as a claim-pair review component, not a document-level fraud classifier.
- Build a contradiction taxonomy before collecting labels.
- Preserve neutral/unknown and annotator disagreement.
- Start with high-precision transparent chronology rules and benign edge cases.
- Evaluate AI-authorship separately from factual consistency and employment
  verification.
- Make false-positive rate at a fixed human-review budget a primary metric.
- Keep every signal separately visible; do not collapse them into a single fraud
  score or ranking penalty.
