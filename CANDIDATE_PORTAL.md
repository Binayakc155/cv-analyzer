# Candidate portal

The candidate portal is implemented under `frontend/src/app/candidate/` and uses the same-origin BFF at `/api/backend/*`. It consumes the existing FastAPI contracts for resumes, extraction, skills, jobs, matching, recommendations, applications, inconsistency review, skill gaps, roadmaps, and reports.

## Privacy and review controls

- Candidate pages request only the signed-in candidate's data.
- Access and refresh tokens remain HttpOnly cookies; browser code does not receive bearer tokens.
- Resume sharing requires an explicit application confirmation and withdrawal revokes employer access.
- Scores are experimental evidence, not hiring probabilities.
- Inconsistency results are neutral review observations, not fraud findings.
- Skill gaps remain prototype-only with `qualified: false`; absent evidence does not prove absent skill.
- Roadmap progress is candidate-reported and does not verify mastery.

## Routes

`/candidate`, `/candidate/resumes`, `/candidate/skills`, `/candidate/jobs`, `/candidate/matching`, `/candidate/recommendations`, `/candidate/applications`, `/candidate/review`, `/candidate/gaps`, `/candidate/roadmap`, `/candidate/reports`, and `/candidate/settings`.

## Verification

The Phase 13H Playwright run used fictional data in `cv_analyzer_test` and passed 6/6 tests. Phase 13I-E reran the full browser regression plus the candidate refinement test: 8 passed, 0 failed, 0 skipped. Evidence is in `reports/candidate_portal_ui_verification_v2.json` and `samples/screenshots/phase13i_e/manifest.json`. OCR, antivirus scanning, production parser isolation, cross-browser testing, screen-reader testing, and production readiness remain outside the local prototype claim.

## Phase 13I-E refinement

- Candidate navigation is grouped into Overview, Resume intelligence, Job discovery, Applications, Career development, and Reports & account while preserving every existing route.
- Candidate page headers now provide breadcrumbs, contextual next actions, and persistent evidence-led review language.
- Resume upload has an accessible file label, drag state, live status, privacy guidance, safe small-file sizing, and responsive table handling.
- Extraction presents human-readable structured fields first and keeps the escaped technical payload behind disclosure. Entity offsets, evidence, provenance, warnings, and review flags remain intact.
- Skills, matching, recommendations, inconsistency review, skill gaps, roadmaps, and reports use one primary evidence surface each, reducing repeated cards without removing traceability.
- Backend contracts, scoring/recommendation formulas, model artifacts, authorization, database schema, employer/admin portals, and the landing page were not changed.

Detailed design decisions are in `CANDIDATE_PORTAL_REDESIGN_V2.md`; machine-readable evidence is in `reports/candidate_portal_redesign_v2.json` and `reports/candidate_portal_ui_verification_v2.json`.

## Phase 15C workspace refinement

- Candidate navigation is now grouped as Workspace, Opportunities, Career growth and Account; existing supported routes remain unchanged.
- The candidate shell has a compact product rail, quieter active states, thin borders, theme-aware surfaces, refined page-header hierarchy, responsive mobile drawer treatment and candidate-scoped interaction polish.
- Settings remains the supported location for profile management; no unsupported standalone profile route was added.
- Phase 15C evidence is recorded in `CANDIDATE_UI_V3_DESIGN_SPEC.md`, `CANDIDATE_UI_V3_ACCEPTANCE_REPORT.md`, `reports/candidate_ui_v3_verification.json` and `samples/screenshots/phase15c/manifest.json`.
- Employer and administrator shells, FastAPI/BFF contracts, model outputs, scoring, privacy boundaries and review-required language remain outside the candidate-only presentation layer.
