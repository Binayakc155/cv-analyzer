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

The Phase 13H Playwright run used fictional data in `cv_analyzer_test` and passed 6/6 tests. Evidence is in `reports/browser_testing_verification_v1.json` and `samples/screenshots/phase13h/manifest.json`. OCR, antivirus scanning, production parser isolation, cross-browser testing, and production readiness remain outside the local prototype claim.
