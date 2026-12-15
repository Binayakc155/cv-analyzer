# Phase 17A.3 — Find Jobs V2

Implemented a unified local candidate job-discovery surface at `/candidate/jobs`.

## Implemented

- Published-job browsing from the existing candidate API.
- Recommended/all tabs, title/skill text search, company text search, location and employment filters, and clear filters.
- Candidate-private recommendation refresh using the existing recommendation engine.
- Job details with original description, resume selection, compatibility analysis, weighted-score calculation, matched-skill evidence, review-needed requirements, and skill-gap entry point.
- Explicit application confirmation using the existing ownership and duplicate-protection API.
- Empty, unavailable, loading, and failure states without fabricated scores or job data.

## AI provenance

The existing services remain authoritative: `matching_phase12f_v1`, frozen Sentence-BERT matching, `matching_bert_v1`, `matching_context_v1`, `recommendation_hybrid_v1_tuned_fusion`, and `skill_gap_hybrid_v3_bert`. The documented weighted scoring implementation remains 35/15/20/10/10/5/5; unavailable features remain unavailable.

## Limitations

The full Phase 17A.3 browser workflow and screenshot evidence are not yet accepted. The isolated browser harness previously timed out during fixture preparation after one unrelated browser test passed. No production-readiness or real-world AI accuracy claim is made.
