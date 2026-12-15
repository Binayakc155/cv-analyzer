# Phase 17A.3 — Recommendation Verification

The unified page uses the existing persisted recommendation list and can refresh recommendations for the selected extracted resume. The backend excludes unpublished jobs, closed jobs, and stale recommendation records from the candidate recommendation workflow. Recommendation relevance remains distinct from compatibility scoring and is labeled as a prototype review signal rather than a hiring probability.

Automated verification completed: frontend TypeScript and ESLint passed; Next.js production build passed; focused backend resume, database-model, and authentication tests passed (5 tests). Full browser acceptance remains pending isolated fixture-run completion.
