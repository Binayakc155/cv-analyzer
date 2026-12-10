# Core AI Architecture V2

## Design objective

The proposed architecture strengthens the two core research tracks while keeping
screening relevance and integrity review separate. It is a design document only;
no modules or APIs are added in Phase 14B.

```text
Resume + JD
   |
   +--> bounded document parsing and section segmentation
   |       |
   |       +--> NER/entity spans + regex contacts + offsets
   |       +--> canonical taxonomy and normalization
   |       +--> claim/relation graph with uncertainty
   |
   +--> Screening Engine V2 --------------------+
   |       skill/requirement evidence             |
   |       qualification and experience views    |--> evidence packet
   |       bi-encoder retrieval                  |    + review/abstain state
   |       cross-encoder reranking               |    + provenance
   |       structured LTR                         |
   |                                             |
   +--> Integrity Engine V2 ---------------------+
           deterministic chronology rules
           claim-pair NLI: entailment/contradiction/unknown
           temporal/knowledge-graph checks
           duplicate and density signals
           document integrity signals
           separate external verification state
```

## Shared evidence layer

Reuse:

- `models/ner_pipeline_v1/pipeline.py` for 14-category spans, offsets, regex
  contacts, constrained BIO decoding, and long-document windows;
- the existing taxonomy/alias parquet files and context skill engine;
- current model registry, lazy loader, CPU device, bounded cache, and inference
  semaphores;
- existing provenance, review-required, null, stale, disagreement, and
  authorization contracts.

Add conceptually, after annotation design:

- section segmentation with offsets;
- claim objects: subject, predicate, value, qualifier, temporal scope, source
  span, extraction source, and uncertainty state;
- relation edges: employed-at, held-title, used-skill, built-project,
  earned-degree, attended-university, holds-certification, and date relations;
- explicit `unknown`, `not_stated`, `contradictory`, `review_required`, and
  `externally_verified` values.

The graph must not silently convert proximity into fact. Every inferred edge
requires evidence and a review status.

## A. Advanced CV Screening Engine V2

### Stage A1: Retrieval

Use the existing fine-tuned SBERT/FAISS path as the baseline. Evaluate E5 and
BGE bi-encoders only as controlled alternatives. Use skill and occupation
normalization as filters/features, not as automatic qualification.

Outputs: candidate IDs, retrieval scores, retrieval rank, encoder version,
available evidence, and retrieval abstention.

### Stage A2: Requirement and evidence understanding

For each JD clause and resume claim:

- classify mandatory/preferred/optional/not-required/unspecified;
- classify entailment/contradiction/unknown for explicitly paired evidence;
- preserve clause conditions, negation, section, offsets, and source;
- separate claimed, extracted, candidate-confirmed, and externally verified.

Start with current rules and BERT models. Evaluate an NLI DeBERTa cross-encoder
only on short marked claim pairs, with explicit abstention for long or ambiguous
inputs.

### Stage A3: Structured qualification views

Build separate feature groups for:

- skill identity, evidence type, status, recency, and context;
- experience role/title, duration, seniority, scope, and outcomes;
- education level/field/institution equivalence;
- certification identity, issuer, validity, and evidence;
- project role, technology, outcome, and job relevance;
- transferable skills mapped through ESCO/O*NET or an approved local graph.

Unavailable values remain null. A missing education or certification mention does
not become a negative qualification.

### Stage A4: Ranking

Evaluate:

1. current neural pointwise ranker;
2. structured LambdaMART baseline;
3. pairwise neural ranker;
4. listwise ranker only with adequate job-level labels.

Keep `experimental_ranked`, `evidence_review`, `not_reranked`, and `withdrawn`.
Do not use integrity flags as ranking penalties. Ranking explanations must point
to evidence features and unavailable components, not post-hoc invented reasons.

## B. Advanced CV Integrity and Contradiction Engine V2

### Stage B1: Deterministic validators

Extend the current chronology detector with explicit handling for month/year
precision, current roles, overlaps, consulting, internships, career gaps, title
changes, and date uncertainty. Each finding includes rule ID, input spans,
normalization convention, and review severity.

### Stage B2: Claim-pair semantic checks

Pair only claims that share a subject/relation or are explicitly linked by the
graph. Run local NLI for entailment, contradiction, and unknown. Do not compare
every sentence with every other sentence. Preserve both source spans and model
disagreement.

### Stage B3: Temporal and knowledge-graph plausibility

Use version/date resources for technology and credential plausibility. Return
`plausibility_review` or `unknown` when source dates are uncertain. A technology
release mismatch is not proof that the candidate did not use it.

### Stage B4: Weak content and document signals

Run duplicate/template similarity, repeated-keyword density, section-context
coverage, metadata/parser diagnostics, and optional AI-authorship classification
as separate channels. These signals should never be merged into a fraud score.

### Stage B5: External verification boundary

Any employer or credential verification must be explicit, consented, audited,
source-attributed, and separate from model inference. This is not part of the
local AI model and must not silently query external services.

## Output contract concept

Each track returns an evidence packet:

```json
{
  "track": "screening|integrity",
  "status": "complete|review_required|insufficient_evidence|unknown",
  "claims": [],
  "findings": [],
  "model_provenance": {},
  "available_components": {},
  "disagreement": [],
  "abstention": {"reason": null},
  "human_review_required": true,
  "automatic_rejection": false
}
```

The actual application contract should be designed only after the benchmark and
annotation schema are approved. Scores must retain scale, calibration status,
available weight, and null semantics.

## Operational constraints

- CPU-first local inference and offline mode remain defaults.
- Heavy pairwise NLI must be bounded by candidate/claim counts and worker
  backpressure.
- No model loads during FastAPI startup.
- Model versions, artifact hashes, data revision, and experiment ID travel with
  every persisted result.
- Only authorized users see candidate evidence; administrator monitoring remains
  operational-only.
- Production deployment requires worker isolation, parser sandboxing, antivirus,
  rate limits, and capacity tests before any claim of readiness.
