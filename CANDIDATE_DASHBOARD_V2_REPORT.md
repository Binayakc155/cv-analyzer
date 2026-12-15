# Phase 17A.1 Candidate Dashboard v2 Report

## Result

The candidate dashboard now focuses on five user tasks: welcome, resume readiness, job discovery and application tracking. Technical analytics and research summaries were removed from the dashboard surface while the underlying APIs and analysis pages remain available.

## Removed from the dashboard

- Persisted-data and canonical-skill terminology
- Evidence-link counts, charts and roadmap progress
- Detailed processing charts and latest-analysis card
- Research review summary, raw activity labels and repeated warnings

## Data correctness

The dashboard still reads the existing candidate dashboard API. Active applications are calculated by excluding records whose status is `withdrawn`; totals and skill/recommendation counts are not hardcoded. The backend sets resume extraction to `completed` when document extraction persists successfully, while skill links are persisted by the separate skill-extraction operation. Therefore a completed extraction with zero skills can be a legitimate state until skill extraction is run; no records were changed to improve presentation.

Company name is rendered as unavailable because the existing candidate job contract does not provide a company field. No employer identity is inferred.

## Verification

- TypeScript: passed.
- ESLint with zero warnings: passed.
- Production build: pending.
- Browser scenarios and screenshots: pending a persistent local demo process.
- Backend regression: not rerun in this focused UI turn.

