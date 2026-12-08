# Resume inconsistency detection

Phase 12H adds review-oriented chronology analysis at:

- `POST /api/v1/resumes/{resume_id}/anomalies/analyze`
- `GET /api/v1/resumes/{resume_id}/anomalies`
- `GET /api/v1/anomalies/{analysis_id}`

The primary engine is the original rule-based `ChronologyDetector`. It preserves the exact feature order `actual_duration`, `claimed_years`, `duration_difference`, `absolute_difference`, and `reversed_dates`. The local autoencoder artifacts are loaded lazily as an experimental supplementary signal; they never replace the rule engine.

Employment records are prepared conservatively from extraction evidence. Month-year and year-only dates, current/missing dates, ambiguous relationships, concurrent work, and resume-wide claims are retained as review-required evidence. Missing information becomes `insufficient_evidence`; overlapping employment is not treated as proof of inconsistency.

Every result contains evidence, feature/model outputs, reference date, timing, provenance, and `review_required: true`. `no_inconsistency_detected` means only that this check found no rule signal; it does not verify truthful employment history. The system produces no fraud probability, no rejection decision, no ranking penalty, and no automatic application status changes.

Candidates can analyze their own resumes. Employers require an active application explicitly sharing that resume for a job they own; withdrawal revokes access. Administrator access is not implicitly granted.

Production requirements still include antivirus scanning, stronger parser/model isolation, and background workers for CPU-heavy processing. Results are based on fictional/synthetic prototype evidence and require human review.
