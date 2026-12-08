# Backend performance report — Phase 12L

The measurements in `reports/backend_performance_v1.json` were collected on the local Windows CPU environment using fictional short inputs and offline local artifacts. The benchmark measured cold and warm calls, process RSS, report serialization, API latency, a database dashboard query, cache status, and four concurrent dashboard calls.

Observed cold/warm timings:

- Matching: 5.8367 s / 0.3843 s; cold RSS delta approximately 1,402.33 MB.
- Recommendation: 0.7878 s / 0.0643 s; cold RSS delta approximately 105.14 MB.
- Skill gap: 3.7682 s / 0.0006 s; cold RSS delta approximately 860.47 MB.
- Ranking: 5.6194 s / 0.2360 s; cold RSS delta approximately 957.75 MB.
- Candidate dashboard query: 0.1010 s; direct database health query: 0.0014 s.
- PDF serialization: 0.0269 s; JSON/CSV serialization approximately 0.0001 s each.
- API median latency: `/health` 0.0039 s, `/health/database` 0.0056 s, `/openapi.json` 0.0053 s.

Warm latency benefits from the bounded lazy caches. Peak observed process RSS in this combined sequential benchmark was approximately 3,802.89 MB, below the approximately 15.4 GiB local machine capacity but too high for unconstrained concurrent model workers. Four concurrent candidate-dashboard calls completed in 0.1902 s using four database sessions. Semaphores currently serialize heavy inference per process. Production scaling requires measured worker limits, queue backpressure, and external rate limiting.
