# Resume–JD matching (Phase 12F)

`POST /api/v1/matching/analyze` accepts a candidate-owned `resume_id` and a published `job_id`. It combines the existing skill engine, requirement rules, frozen SBERT semantic similarity, original BERT classification, and context-aware BERT classification. It returns canonical overlap, mandatory/preferred coverage, evidence explanations, model disagreement, and one of `No Fit`, `Potential Fit`, or `Good Fit`.

This phase does not implement the Phase 12G weighted match score or candidate ranking. Softmax outputs are not calibrated hiring probabilities, and no candidate is automatically rejected. Every result is review-required and retains model versions and content versions. Updating a job or resume causes later reads to mark older results stale.

Inference is local, offline, CPU-only, lazy-loaded, and bounded to one concurrent matching operation for local development. Production should use isolated workers and an explicit authorization workflow for employer access.
