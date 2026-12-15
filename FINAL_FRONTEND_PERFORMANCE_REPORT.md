# Final Frontend Performance Report

## Measurement method

Navigation Timing and Paint Timing were collected by Playwright in Chromium
140 at 1440x900 against the local production Next server on port 13000. The
backend ran on port 18000 and the isolated database was `cv_analyzer_test`.
The measurements are single local observations, not production budgets.

## Actual measurements

| Surface | DOMContentLoaded | Load | Response | FCP | Transfer |
| --- | ---: | ---: | ---: | ---: | ---: |
| Landing | 105 ms | 526 ms | 21 ms | 464 ms | 16,722 B |
| Login | 123 ms | 123 ms | 15 ms | 204 ms | 4,730 B |
| Candidate overview | 241 ms | 241 ms | 46 ms | 268 ms | 2,918 B |
| Employer overview | 73 ms | 73 ms | 24 ms | 88 ms | 2,918 B |
| Administrator overview | 221 ms | 221 ms | 65 ms | 224 ms | 2,901 B |

The source measurements are preserved in
`frontend/test-results/phase15f-performance.json` and summarized in
`reports/final_frontend_performance_v1.json`.

## Motion and implementation review

The reviewed motion uses opacity/transform and explicit transitions. The
landing hover movement is now fine-pointer gated. Existing reduced-motion
rules remain in place. No artificial loading delay or fake progress was added.

## Limitations

No real-device frame recording, CPU/network throttling, Web Vitals field data,
concurrency/load test or cross-browser comparison was run. The local numbers
must not be treated as production SLOs.

