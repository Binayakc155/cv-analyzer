# Advanced AI Frontend Integration V1

## Scope

Phase 14H-2 adds an additive, opt-in frontend surface for the Phase 14H-1 experimental core-AI endpoints. Existing screening, matching, review, ranking, authentication and portal workflows remain the default experience. The integration does not change model artifacts, scoring algorithms, persistence schemas or authorization rules.

## Integrated surfaces

| Surface | Authorized workflow | UI behavior |
| --- | --- | --- |
| Candidate screening preview | Candidate-owned extracted resume and published job | Explicit enable action, actual preview response, null-aware feature breakdown and review notice |
| Candidate integrity preview | Candidate-owned resume | Explicit enable action, evidence claims/findings, uncertainty and no-fraud-verdict notice |
| Employer ranking preview | Employer-owned job with eligible active applications | Explicit enable action, actual rank states, evidence-review status and not-reranked candidates |
| Employer integrity preview | Employer with an active submitted application share | Authorized resume/application pair, evidence-only integrity display and neutral wording |
| Administrator model transparency | Sanitized operational model metadata | Registered alternatives and qualification gates only; no model loading or private content |

The browser calls only the same-origin Next.js BFF. The BFF has exact allowlist entries for the three experimental POST paths; it does not expose a general backend proxy or bearer tokens to browser code.

## Data and interpretation rules

- `evidence_review`, `not_reranked`, unavailable and null values are rendered as states, not converted to zero or hidden.
- Experimental scores are shown on their backend-provided scale and are not hiring probabilities.
- Integrity findings are review observations. The UI displays `fraud_verdict` as unavailable/null and never labels a candidate fraudulent.
- `production_qualified=false` and `independent_evaluation_completed=false` remain visible through the preview notices and provenance panels.
- The interface does not invent confidence, proficiency, dates, prerequisites, progress, ranking positions or score components.
- Existing application matching, ranking, review and recommendation surfaces remain available beside the experimental previews.

## Implementation

- `frontend/src/lib/api/experimental.ts` contains typed API clients for screening, integrity and ranking previews.
- `frontend/src/components/visualizations/experimental-ai.tsx` contains reusable preview notices, result panels and evidence renderers.
- Candidate and employer portals add explicit opt-in panels without auto-running experimental inference.
- Administrator model monitoring adds sanitized experimental metadata only.
- `frontend/src/app/api/backend/[...path]/route.ts` preserves the strict same-origin allowlist.

## Accessibility and responsive behavior

The panels reuse the existing design tokens, cards, badges, notices and visualization components. Controls use labels and keyboard-operable buttons, loading states use honest status text rather than simulated progress, and reduced-motion rules remain controlled by the existing global stylesheet. The phase test captures desktop and mobile views; the broader Phase 13H/13I harness remains the source for the existing theme, focus and reduced-motion regression evidence.

## Verification status

The focused Playwright flow passed three tests against the isolated `cv_analyzer_test` database: candidate screening/integrity, employer ranking/authorized integrity, and unauthenticated BFF rejection. Screenshots are stored under `samples/screenshots/phase14h2/`. Full frontend and backend verification results are recorded in `reports/experimental_frontend_verification_v1.json` and `reports/advanced_ai_browser_acceptance_v1.json`.

This is local integration evidence only. Independent human-labelled evaluation, cross-browser/device coverage, load testing, penetration testing and production qualification remain pending.
