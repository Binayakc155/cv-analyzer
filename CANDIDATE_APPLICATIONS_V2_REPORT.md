# Phase 17A.4 — Candidate Application Management

Status: implemented locally; browser acceptance pending.

The candidate Applications view now uses the existing candidate-owned application API and provides:

- total, active, submitted and withdrawn counts;
- search by the available job title/description;
- all, active and closed filters;
- actual application cards with job, location, creation date, status and submitted resume when available;
- details for the current persisted application record;
- candidate-authorized withdrawal with confirmation and preserved application history;
- explicit unavailable states for compatibility scores, interview details, employer feedback and historical status events that are not returned by the current API/schema.

No backend schema, authorization rule, model artifact, cloud setting or application contract was changed. Employer sharing revocation and stale-result handling continue through the existing withdrawal endpoint.

## Verification

- Frontend typecheck: passed.
- Frontend ESLint with zero warnings: passed.
- Frontend production build: passed.
- Python compilation: passed.
- Focused backend integration/model/auth tests: 4 passed.
- Browser screenshots and full Playwright acceptance: not claimed in this run; the isolated browser fixture setup was not rerun.

The implementation is not a production-readiness claim. A future browser run should use only isolated fictional fixtures and verify candidate ownership, withdrawal, responsive layout, keyboard access and explicit unavailable states.
