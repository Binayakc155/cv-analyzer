# Backend testing report — Phase 12L

The Phase 12L workflow test uses fictional data against the isolated PostgreSQL test database and actual offline local model artifacts. It covers candidate, employer, administrator, report, withdrawal, and disabled-account paths. Existing phase tests remain in the collection.

Verification commands:

```powershell
\.venv\Scripts\python.exe -m pytest -q
\.venv\Scripts\python.exe -m compileall -q app scripts migrations tests
\.venv\Scripts\python.exe -m pip check
\.venv\Scripts\python.exe scripts\verify_model_runtime.py
```

The final test counts and warnings are recorded in `reports/backend_final_verification_v1.json`. Model smoke verification is separately recorded in `reports/model_runtime_verification_v1.json`; it is not a research quality or hiring-suitability evaluation.
