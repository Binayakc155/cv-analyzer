# Employer portal redesign V2

Phase 13I-F refines the employer workspace as an evidence-led recruitment operations surface. It preserves the existing FastAPI contracts, BFF allowlist, application-scoped resume authorization, ranking behavior, report formats, and candidate-consent rules.

## Refinements

- Grouped navigation separates overview, recruitment, insights/reports, and account tasks.
- Every employer page now exposes a breadcrumb and contextual next actions without inventing workflow stages.
- A persistent scope banner explains that the workspace shows persisted recruitment signals and explicitly authorized candidate evidence.
- Job management keeps draft, published, and closed states, JD extraction, review-required requirement records, and employer-owned CRUD intact while retaining persistent labels.
- Application filtering, ranking selection, and review entry points remain tied to employer-owned jobs and active submitted applications.
- Ranking and inconsistency surfaces retain experimental, unavailable, withdrawn, evidence-review, and human-review states. No score is presented as a hiring probability or automatic decision.
- Reports remain authorized, stale-aware, and protected by the existing report manager and BFF download paths.

## Accessibility and responsive behavior

The refinement uses existing design tokens, visible focus treatment, keyboard-operable navigation, persistent form labels, responsive tables, light/dark themes, and the existing reduced-motion CSS. Browser verification covered 360px, 390px, and 1440px representative states; the shared harness also retains the 768px and 1024px responsive checks.

## Privacy and interpretation

Employer resume review remains application-scoped and requires explicit candidate sharing. Withdrawn applications revoke access through the backend. Inconsistency findings are neutral observations requiring human review, and ranking/matching values remain research outputs. The interface does not expose candidate-only recommendations, skill gaps, roadmaps, credentials, or private report content.

See `reports/employer_portal_redesign_v2.json` and `samples/screenshots/phase13i_f/manifest.json` for actual verification evidence.
