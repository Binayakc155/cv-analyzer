# Frontend testing guide

Run from `frontend/`:

```powershell
npm.cmd run typecheck
npm.cmd run lint
npm.cmd run build
npm.cmd run test:e2e
```

The Playwright harness starts its own backend on port 18000 and Next.js server on port 13000. It prepares and cleans only `phase13h-` fictional records in `cv_analyzer_test`; it does not touch the development servers on ports 3000/8000 or reset databases. Test output is written under ignored `frontend/test-results/`.

The suite uses one worker because the workflows intentionally share fictional candidate, employer, job, resume, application, ranking, and report state. The sixth workflow depends on earlier serial setup and should be run through the full suite, not as an isolated grep.

Screenshots are written to `samples/screenshots/phase13h/`. The PDF evidence image was rendered temporarily with PyMuPDF and the temporary package was removed; it is not a project dependency.

Do not add real resumes, credentials, tokens, or personal contact information to fixtures. Browser tests verify UI integration and authorization boundaries; backend tests remain authoritative for database, model, and security behavior.
