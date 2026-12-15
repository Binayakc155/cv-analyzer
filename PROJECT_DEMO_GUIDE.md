# Project demonstration guide

Use fictional accounts and the isolated test database. Do not use real resumes or credentials in a demonstration.

1. Start PostgreSQL and the backend with the local scoped application role.
2. Start the frontend from `frontend/` with `npm.cmd run dev`.
3. Register a candidate and employer account through the public landing page.
4. As the employer, publish a fictional job and extract requirements.
5. As the candidate, upload `samples/phase13h-fictional-resume.txt`, run extraction and skills, inspect matching, recommendations, skill gaps, review, and reports.
6. Confirm application sharing explicitly, then return to the employer ranking and authorized review views.
7. Use the administrator account only for aggregate health, sanitized model metadata, users, audit, and operational reports.

When presenting results, state that scores and rankings are experimental, skill gaps are prototype-only with `qualified: false`, inconsistency observations require human review, and roadmap completion does not verify mastery. The final screenshots in `samples/screenshots/phase13i_h/` show fictional evidence only; earlier phase evidence remains under the phase-specific screenshot folders.

## Final acceptance evidence

Run the isolated browser acceptance workflow from `frontend/` with `npm.cmd run test:e2e`. It uses frontend port 13000, backend port 18000, and the `cv_analyzer_test` database. The final local acceptance passed 14 tests and captures public, candidate, employer, administrator, AI visualization, dashboard, report, theme, responsive, and mobile-navigation states. See `FINAL_UI_UX_ACCEPTANCE_REPORT.md` and `reports/ui_ux_final_verification_v1.json` before demonstrating the prototype.

## Experimental core-AI preview demonstration

For the Phase 14H-2 preview, enable the experimental flags only in the isolated browser harness and run from `frontend/`:

```powershell
$env:PHASE14H2_EXPERIMENTAL = "1"
npx.cmd playwright test tests/phase14h2.spec.ts
```

The flow creates fictional candidate/employer accounts, a fictional published job and a fictional resume in `cv_analyzer_test`. It demonstrates explicit candidate screening/integrity opt-in, employer ranking, authorized integrity review and unauthenticated BFF rejection. Experimental scores are review signals, not hiring probabilities; integrity observations are not fraud findings. The six captured images are listed in `samples/screenshots/phase14h2/manifest.json`.

## Final academic demonstration reference

Use [ACADEMIC_DEMONSTRATION_GUIDE.md](ACADEMIC_DEMONSTRATION_GUIDE.md) for prerequisites, exact startup commands, database checks, supported candidate/employer/administrator workflows, experimental preview instructions and troubleshooting. Use fictional records only. Final acceptance evidence and limitations are summarized in [FINAL_PROJECT_ACCEPTANCE_REPORT.md](FINAL_PROJECT_ACCEPTANCE_REPORT.md).

For the final UI sequence, use [FINAL_ACADEMIC_DEMO_GUIDE_V2.md](FINAL_ACADEMIC_DEMO_GUIDE_V2.md) and the selected fictional screenshots under `samples/screenshots/phase15f/`. Present matching and ranking as review signals, integrity findings as neutral observations, skill gaps as prototype-only with `qualified=false`, and roadmap progress as candidate-reported rather than verified mastery.
