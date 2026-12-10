# Candidate portal redesign V2

Phase 13I-E refines the candidate-facing portal into a quieter, evidence-led career workspace. The work preserves the existing FastAPI contracts, same-origin BFF, authentication, authorization, database schema, model artifacts, scoring formulas, recommendation formula, and employer/administrator portals.

## Design direction

The candidate experience now follows the V2 evidence-led recruitment SaaS direction:

- Clear candidate navigation grouped into overview, resume intelligence, job discovery, applications, career development, and reports/account.
- Page-level breadcrumbs, more descriptive page introductions, and contextual next actions.
- One primary evidence surface per workflow, with technical payloads available through progressive disclosure.
- Calm semantic status language: review-required, stale, unavailable, prototype-only, and candidate-reported states remain visible.
- Responsive overflow-safe layouts with light/dark theme evidence and reduced-motion checks.

The implementation used the inspected project-scoped Taste Skill, Impeccable, and Emil design-engineering guidance manually. Optional hooks, launchers, telemetry, external design engines, and new dependencies were not used.

## Candidate surfaces refined

| Surface | Refinement |
|---|---|
| Navigation | Added logical groups, active route semantics, current-route context, and preserved mobile focus/Escape behavior. |
| Overview | Added a factual “workspace at a glance” hierarchy, persisted-data label, clearer activity/review summary, and direct next actions. |
| Resumes | Added an accessible file label, drag state, live upload status, privacy guidance, `<1 KB`-safe file sizing, responsive table overflow, and clearer extraction states. |
| Extraction | Replaced the default JSON wall with readable structured fields, preserved source evidence and model provenance, and retained an escaped technical payload disclosure. |
| Skills | Reused the structured evidence table with canonical names, status filters, evidence expansion, and explicit non-proficiency language. |
| Matching | Kept backend score/null semantics, added the existing score breakdown beside stored results, and clarified scale/review/hiring-probability limits. |
| Recommendations | Kept the existing configured fusion and structured evidence cards; clarified candidate-private, stale, and experimental interpretation. |
| Applications | Added persistent labels, human-readable job/resume references where returned, explicit sharing confirmation, raw backend status preservation, and withdrawal language. |
| Inconsistency review | Replaced raw flags JSON with the existing neutral employment timeline and safe provenance surface. |
| Skill gaps | Consolidated the comparison surface, preserved `qualified: false`, and kept all candidate confirmation decisions available. |
| Roadmap | Consolidated the roadmap visualization, retained returned prerequisites/objectives only, and preserved candidate-reported progress wording. |
| Reports | Preserved the existing authorized report manager and download/delete controls. |

## Integrity and privacy controls

- No candidate data, score, confidence, proficiency, date, prerequisite, recommendation, or progress value is invented by the frontend.
- Null and unavailable backend values remain unavailable; the frontend does not add scoring formulas.
- Scores remain experimental signals, not employment or hiring probabilities.
- Inconsistency observations remain neutral review evidence, not fraud or dishonesty findings.
- Skill-gap output remains prototype-only and `qualified: false`; absent resume evidence is not treated as skill absence.
- Roadmap progress remains candidate-reported and does not verify mastery.
- Candidate ownership, explicit resume sharing, withdrawal revocation, HttpOnly cookies, CSRF, BFF allowlisting, and authorized downloads remain unchanged.
- Resume text is rendered as escaped React text and technical extraction payloads remain in escaped `<pre>` content.
- Only fictional Phase 13H data was used for browser evidence.

## Verification

- Frontend typecheck: passed.
- Frontend ESLint: passed with `--max-warnings=0`.
- Production build: passed; 36 routes generated.
- Browser regression: 8 passed, 0 failed, 0 skipped using Chromium, Playwright 1.55.1, frontend port 13000, backend port 18000, and isolated `cv_analyzer_test` fixtures.
- Backend regression: 40 passed, 0 failed, 0 skipped.
- Compilation: passed.
- Virtual-environment `pip check`: passed.
- JSON validation: passed for 37 report/manifest JSON files.
- Existing warnings: six scikit-learn serialization compatibility warnings (artifacts serialized with scikit-learn 1.6.1, runtime 1.8.0).

Screenshot checksums and comparison limitations are recorded in [`samples/screenshots/phase13i_e/manifest.json`](samples/screenshots/phase13i_e/manifest.json). Machine-readable results are in `reports/candidate_portal_redesign_v2.json` and `reports/candidate_portal_ui_verification_v2.json`.

## Remaining limitations

This is not a production-readiness or complete WCAG conformance claim. The local evidence does not cover axe/Lighthouse, screen readers, Firefox/WebKit, real devices, zoom/high contrast, assistive technology, load testing, penetration testing, antivirus/parser isolation, or deployment infrastructure. Historical before screenshots were not available for dashboard, skills, recommendations, or skill gaps; those surfaces have after captures only and the limitation is recorded in the manifest.
