# Experimental Dashboard Verification V1

## Acceptance summary

The experimental dashboard integration was verified with fictional accounts and the isolated `cv_analyzer_test` database. The test harness enabled the three server-side experimental flags only for that run; normal application defaults remain disabled.

| Workflow | Result | Evidence |
| --- | --- | --- |
| Candidate opt-in screening preview | Passed | Actual API response rendered with score scale, feature availability, retrieval and review state |
| Candidate opt-in integrity preview | Passed | Actual claims/findings/evidence rendered; fraud verdict remained null |
| Employer opt-in ranking preview | Passed | Actual ranking response rendered with rank/status and review state |
| Employer authorized integrity preview | Passed | Active submitted application authorization and evidence panel verified |
| Unauthenticated experimental BFF POST | Passed | Request rejected with HTTP 401 |
| Mobile layout evidence | Passed | Candidate and employer mobile screenshots captured |

The actual experimental response observed during the browser run included a screening `experimental_score` of `0.000` and `ranking_score` of `0.489`, plus unavailable feature states. These are recorded as observed prototype outputs only; they are not accuracy or hiring claims.

The normal Playwright regression command collected 17 tests, passed 14, failed 0 and skipped 3. The three skips are the same explicit 14H-2 tests, which require `PHASE14H2_EXPERIMENTAL=1`; the dedicated flagged run passed all three.

## Safety and authorization checks

- Candidate actions used the candidate's own resume and published job.
- Employer ranking used an employer-owned job.
- Employer integrity used the resume and application identifiers from an active submitted application.
- The BFF rejected an unauthenticated experimental request.
- No browser token or credential was placed in screenshot artifacts.
- No private candidate recommendation, skill-gap or roadmap content was added to the employer surface.
- No automatic rejection control or fraud verdict was introduced.

## Limitations

The browser run is Chromium-only local evidence. It does not establish real-world model quality, fairness, calibration, cross-browser compatibility, production security, performance under load or deployment readiness. Independent evaluation remains incomplete and all experimental outputs require human review.
