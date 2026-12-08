# Skill extraction (Phase 12F)

The local taxonomy contains 276 canonical skills and 306 aliases (`local_curated_v1`). `scripts.sync_skill_taxonomy` imports canonical rows idempotently into `skills` using the stable artifact `skill_id` as `skill_key`; aliases remain versioned local inference data because no alias table exists in the approved schema.

`POST /api/v1/resumes/{resume_id}/skills/extract` uses the existing `SkillEngine` in hybrid mode after a resume has been parsed. It preserves evidence offsets, aliases, context decisions, review candidates, and possession states. Only applied, experienced, or familiar non-conflicting claims are positive claims. Aspirational, negated, unspecified, contradictory, unknown, and ambiguous mentions are not confirmed skills.

`GET /api/v1/resumes/{resume_id}/skills` returns persisted evidence summaries. All outputs are prototype signals requiring review.

## Verification

The verified examples distinguish “Experienced Python developer”, “Planning to learn Python”, and “No experience with Python”. The first is positive; the latter two are not.
