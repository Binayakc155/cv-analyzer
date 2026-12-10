# Administrator portal redesign V2

Phase 13I-F refines the administrator workspace for operational clarity while preserving its intentionally narrow privacy boundary. No backend contract, authentication rule, database schema, model artifact, or monitoring calculation was changed.

## Refinements

- Grouped navigation separates overview, operations, reports, and account tasks.
- Every administrator page now exposes a breadcrumb and contextual next actions.
- A persistent scope banner states that the workspace monitors service readiness and account operations without private candidate content.
- User management retains bounded search, role/status filters, pagination behavior, confirmation prompts, self-disable prevention, and last-administrator safeguards. Filter controls now have persistent labels and account actions include descriptive accessible names.
- Health and model pages continue to distinguish live checks, historical runtime verification, prototype qualification, synthetic evaluation evidence, and unavailable telemetry.
- Audit filtering has a persistent label and continues to present bounded operational events only.
- Operational reports remain sanitized, authorized, downloadable, and deletable through the existing report manager.

## Accessibility and responsive behavior

The refinement reuses the V2 semantic tokens, focus treatment, table primitives, status notices, and reduced-motion behavior. Browser verification covered 390px administrator views and the existing desktop route workflow. No complete WCAG conformance claim is made.

## Privacy and interpretation

Administrator pages do not expose resume text, extraction evidence, recommendations, skill gaps, roadmaps, credentials, model paths, or private recruitment content. Model monitoring is a sanitized operational view: runtime verification is not real-world accuracy, fairness, or hiring validity, and skill-gap qualification remains false.

See `reports/administrator_portal_redesign_v2.json` and `samples/screenshots/phase13i_f/manifest.json` for actual verification evidence.
