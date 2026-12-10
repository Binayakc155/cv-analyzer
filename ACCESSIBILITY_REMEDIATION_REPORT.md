# Accessibility remediation report

Phase 13I-C addresses the six priority findings from the Phase 13I-B audit and records what was verified locally. This report does not claim complete WCAG 2.2 AA conformance.

## Remediation status

| Finding | Implementation | Evidence | Status |
|---|---|---|---|
| Ranking position zero | Ranking visualizer treats non-positive ranks and review/withdrawn states as `Not ranked`. | Employer ranking screenshot and browser assertion that no exact `0` position cell is rendered. | Resolved locally |
| Filesystem path exposure | Existing same-origin BFF now sanitizes provenance-only JSON fields; the visual component whitelists safe metadata as defense in depth. Backend response models and stored artifacts were not changed. | Extraction response text contains no `models/` path; screenshot states local artifact paths are withheld. | Resolved locally |
| Persistent form labels | Employer title, location, employment type, status, and description now have visible labels and associated IDs. Original placeholders remain as supplementary hints. | Playwright label assertions and screenshot. | Resolved locally |
| Focus management | Shared dialog uses labelled modal semantics, initial focus, Escape, focus containment, and return focus. Mobile navigation exposes state, supports Escape, traps focus while open, and returns focus to its trigger. | Code inspection and live mobile-menu keyboard assertion. Shared dialog live coverage remains limited. | Implemented; dialog-specific live test pending |
| Raw recommendation JSON | Candidate recommendation cards use structured job, relevance, semantic, skills, stale, model, explanation, and review fields. | Existing recommendation workflow passes and retains “Experimental relevance output” language. | Resolved locally |
| Destructive action names | Candidate resume and employer job delete buttons have specific accessible names while retaining confirmation prompts. | Existing accessible-control scan, direct browser assertions, and screenshots. | Resolved locally |

## WCAG-oriented checks

- Keyboard: mobile menu open/close, Escape, focus return, visible focus ring, form controls, and browser workflow navigation were tested.
- Names and labels: existing public control scan plus employer form label assertions passed; icon-only delete actions are named.
- Semantics: dialog labels and modal state, navigation labels, tab roles, table headers, progressbar labels, status notices, and escaped entity text were inspected.
- Motion: reduced-motion CSS is present; pulse, smooth scrolling, and explicit transitions are covered by the media rule. A real OS-level reduced-motion browser run remains pending.
- Responsive: the existing suite checked 360, 390, 768, 1024, and 1440 pixel widths for horizontal overflow; new screenshots cover mobile and desktop representative pages.
- Contrast: semantic light/dark tokens and screenshots were manually reviewed. No automated contrast analyzer was installed or run.

## Remaining verification limits

- No axe, Lighthouse accessibility audit, screen reader, Firefox, WebKit, real-device, zoom, high-contrast, or assistive-technology run was performed.
- The shared dialog implementation is code-reviewed but not exercised by a dedicated browser workflow in the existing suite.
- Dynamic Codex skill discovery still requires a new session/reload; local skill payloads were verified and used manually.
- Browser evidence is local integration evidence, not a production accessibility certification.

## Security note

The provenance fix is intentionally at the existing BFF response boundary and does not change FastAPI schemas or backend model records. The browser receives safe model/version/runtime fields, while private artifact paths remain server-side. No credentials, resume contents, model files, or external services were used in this verification.
