# Weighted match scoring (Phase 12G)

`POST /api/v1/matching/{match_id}/score` reuses the original scoring engine without changing its weights: mandatory 35%, preferred 15%, contextual 20%, semantic 10%, experience 10%, education 5%, and certifications 5%.

Unavailable experience, education, and certification evidence remains null. Available-weight renormalization and null-score behavior are preserved. Negated, aspirational, mixed, unresolved, and review-required evidence is not counted as confirmed skill possession.

Scores are experimental research signals, not hiring probabilities. They require human review and do not automatically reject candidates.
