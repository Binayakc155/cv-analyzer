# CV Analyzer

Backend foundation for the CV Analyzer project.

## Local setup

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements-dev.txt
Copy-Item .env.example .env
```

VS Code is configured to use `.venv\\Scripts\\python.exe` automatically. Python 3.12 is preferred for future ML compatibility, but Python 3.12 was not installed on the development machine during Phase 12A2; the current isolated environment uses Python 3.13.2.

Run the API:

```powershell
uvicorn app.main:app --reload
```

The health endpoint is available at `GET /health`.

Database setup (Phase 12C):

```powershell
Copy-Item .env.example .env
# Set DATABASE_URL to an approved PostgreSQL connection string in .env.
.\.venv\Scripts\python.exe -m alembic upgrade head
```

The local PostgreSQL 19 Windows service is the verified database runtime. Docker Compose remains optional. The database readiness endpoint is `GET /health/database`. Run the fictional seed with `.\.venv\Scripts\python.exe -m scripts.seed_database` after configuring `DATABASE_URL`.

Run tests:

```powershell
pytest
```

Install the isolated ML runtime only after the artifact audit and transfer have been verified:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-ml.txt
```

The ML runtime is CPU-first and offline during verification. It uses lazy model loading; FastAPI startup does not load every checkpoint. Runtime verification is recorded in `reports/model_runtime_verification_v1.json`, and dependency decisions are recorded in `reports/model_dependency_compatibility_v1.json`.

## Artifact audit

In Google Colab, mount the project Drive and run:

```python
!python /content/drive/MyDrive/CV_Analyzer/scripts/audit_model_artifacts.py \
  --root /content/drive/MyDrive/CV_Analyzer \
  --output /content/drive/MyDrive/CV_Analyzer/artifact_audit.json
```

The script only reads metadata and writes the requested JSON report. It does not download, alter, or load model checkpoints.

## Phase 12A2 Colab audit notebook

Open `notebooks/phase_12a2_colab_artifact_audit.ipynb` in Google Colab, run the cells, and authorize access to the original Drive project. The notebook writes `artifact_audit.json` inside the Drive project and reuses the existing audit script.

The current project has completed Phase 12B with the selected local artifacts. Do not treat model scores, inconsistency flags, skill gaps, recommendations, or ranking outputs as automatic hiring decisions; human review and verification remain required.

Phase 12C PostgreSQL migration and integration verification is complete. Phase 12D authentication integration is also complete; frontend work and Phase 12E remain deferred.

Authentication (Phase 12D) is implemented under `/api/v1/auth`. Configure a strong `JWT_SECRET_KEY`, issuer/audience, and the scoped application database role in `.env`; never use the PostgreSQL administrator account for the API. See [AUTHENTICATION.md](AUTHENTICATION.md) for endpoint contracts, token lifecycle, roles, and limitations.

Create an administrator only through the controlled local command:

```powershell
.\.venv\Scripts\python.exe -m scripts.create_admin
```

Email verification and password reset are intentionally not implemented without a real delivery provider.

Resume processing (Phase 12E) is implemented in [RESUME_PROCESSING.md](RESUME_PROCESSING.md). Candidate-owned PDF/DOCX/TXT upload, download, extraction, and deletion endpoints are under `/api/v1/resumes`. Resume binaries are stored outside PostgreSQL; OCR, antivirus scanning, and stronger parser isolation remain production prerequisites.

Phase 12F is implemented in [SKILL_EXTRACTION.md](SKILL_EXTRACTION.md), [JOB_MANAGEMENT.md](JOB_MANAGEMENT.md), and [RESUME_MATCHING.md](RESUME_MATCHING.md). It adds taxonomy synchronization, candidate skill extraction, employer-owned job APIs, JD requirements, and review-required offline matching.

Phase 12G is implemented in [APPLICATIONS.md](APPLICATIONS.md), [MATCH_SCORING.md](MATCH_SCORING.md), and [CANDIDATE_RANKING.md](CANDIDATE_RANKING.md). It adds explicit resume-sharing applications, weighted score breakdowns, authorized employer ranking, FAISS retrieval, neural pointwise experimental ranking, abstention states, and withdrawal invalidation.

Phase 12H is implemented in [RESUME_INCONSISTENCY_DETECTION.md](RESUME_INCONSISTENCY_DETECTION.md). It adds review-required chronology analysis, evidence and employment-record preparation, lazy local rule/autoencoder inference, stale versioning, and authorized anomaly history endpoints. Inconsistency observations are not proof of fraud or truthful employment and never cause automatic rejection or ranking penalties.

Phase 12I is implemented in [JOB_RECOMMENDATION.md](JOB_RECOMMENDATION.md). It adds candidate-private recommendations from published local jobs using the verified frozen-SBERT/FAISS hybrid engine, with evidence explanations, versioned persistence, filters, duplicate handling, and stale-state invalidation.

Phase 12J is implemented in [SKILL_GAP_ANALYSIS.md](SKILL_GAP_ANALYSIS.md) and [LEARNING_ROADMAP.md](LEARNING_ROADMAP.md). It adds private skill-gap analysis, candidate confirmations, curated confirmed-gap roadmaps, prerequisite ordering, and progress updates. The BERT prototype remains `qualified: false`.

Phase 12K is implemented in [DASHBOARD_ANALYTICS.md](DASHBOARD_ANALYTICS.md) and [REPORT_GENERATION.md](REPORT_GENERATION.md). It adds role-scoped dashboards and JSON/PDF/CSV report generation with private controlled storage, checksums, provenance, and human-review notices. Sample fictional reports are under `samples/reports/`.

Phase 12L is documented in [BACKEND_COMPLETION_REPORT.md](BACKEND_COMPLETION_REPORT.md), [FRONTEND_INTEGRATION.md](FRONTEND_INTEGRATION.md), and [DEPLOYMENT_GUIDE.md](DEPLOYMENT_GUIDE.md). It completes local backend integration, security audit, performance measurements, model/artifact verification, OpenAPI export, and frontend-readiness preparation. Phase 13A/13B frontend work is implemented locally; this system is not claimed production-ready.

## Phase 13A/13B frontend foundation and authentication

The initial Next.js frontend foundation is under [frontend/](frontend/). It uses the App Router, strict TypeScript, Tailwind CSS, reusable shadcn/ui-style primitives, Lucide icons, Recharts, TanStack Query, React Hook Form, and Zod. See [FRONTEND_ARCHITECTURE.md](FRONTEND_ARCHITECTURE.md), [FRONTEND_DESIGN_SYSTEM.md](FRONTEND_DESIGN_SYSTEM.md), and [frontend/README.md](frontend/README.md).

Run the frontend from PowerShell with `npm.cmd install`, then `npm.cmd run dev` inside `frontend`. Configure `BACKEND_API_BASE_URL` and `FRONTEND_ORIGIN` in ignored `frontend/.env.local`, plus `NEXT_PUBLIC_API_BASE_URL` for the public health client. The `/` landing page and `/login`/`/register/*` flows integrate with FastAPI through same-origin Next.js route handlers. Tokens stay in HttpOnly cookies; role protection is defense-in-depth and FastAPI remains authoritative. See [FRONTEND_AUTHENTICATION.md](frontend/FRONTEND_AUTHENTICATION.md), [LANDING_PAGE.md](frontend/LANDING_PAGE.md), and `reports/frontend_authentication_verification_v1.json`.

Phase 13A2 restored local PostgreSQL readiness and the full backend suite. The application uses the scoped `cv_analyzer_app` role; administrator credentials are not required at runtime. Dependency audit results and remaining major-upgrade decisions are recorded in `reports/frontend_dependency_security_v1.json`.

Phase 13C adds the candidate portal under `/candidate/*`, including resume upload/extraction, skills, published-job browsing, matching, recommendations, explicit applications, inconsistency review, skill gaps, learning roadmaps, and private reports. Feature requests use the same-origin Next.js BFF at `/api/backend/*`; browser code never receives access or refresh tokens. The BFF is explicitly allowlisted and requires CSRF headers for mutations. See `reports/candidate_portal_verification_v1.json` for actual live verification.

## Phase 13D employer portal

Phase 13D adds the employer workspace under `/employer/*` for persisted dashboard metrics, employer-owned job CRUD, JD requirements, applications, authorized shared-resume review, local ranking, neutral anomaly review, analytics, and protected reports. Employer resume access requires an active application share and is revoked after withdrawal; candidate-private recommendations, skill gaps, and roadmaps remain inaccessible. See [EMPLOYER_PORTAL.md](EMPLOYER_PORTAL.md) and `reports/employer_portal_verification_v1.json`. Phase 13E is documented below.
## Phase 13E administrator portal

Phase 13E adds the operational administrator workspace under `/admin/*` for aggregate dashboard metrics, user search/filter/status management, live service/database/migration health, sanitized model registry/runtime monitoring, bounded audit logs, and operational reports. It does not expose private candidate content, credentials, tokens, model weights, or unrestricted proxy access. Account status changes preserve self-disable/last-administrator safeguards and require backend authorization. See [ADMINISTRATOR_PORTAL.md](ADMINISTRATOR_PORTAL.md) and `reports/administrator_portal_verification_v1.json`. Phase 13F visualization work is documented in [AI_VISUALIZATION_GUIDE.md](AI_VISUALIZATION_GUIDE.md) and [EXPLAINABLE_AI_INTERFACES.md](EXPLAINABLE_AI_INTERFACES.md).

Phase 13G adds advanced persisted dashboards and professional reports for all three roles. Candidate, employer, and administrator analytics remain role-scoped and do not infer trends, hiring probabilities, proficiency, or infrastructure telemetry. Reports support authorized JSON/PDF/CSV generation, provenance, checksums, stale state, protected downloads, and deletion confirmation. See [ADVANCED_DASHBOARD_ANALYTICS.md](ADVANCED_DASHBOARD_ANALYTICS.md), [PROFESSIONAL_REPORT_GUIDE.md](PROFESSIONAL_REPORT_GUIDE.md), and the Phase 13G verification reports.

## Phase 13H final frontend integration

Phase 13H adds the dedicated Playwright browser harness, isolated fictional fixtures, responsive and accessibility checks, full role-route coverage, actual candidate/employer/administrator workflows, screenshot evidence, and PDF visual inspection. Its dedicated Chromium suite passed 6/6 tests; backend regression remained 40 passed with zero failures or skips. The final Phase 13I-H acceptance suite passed 14/14 tests. See [FRONTEND_ACCEPTANCE_REPORT.md](FRONTEND_ACCEPTANCE_REPORT.md), [FRONTEND_TESTING_GUIDE.md](FRONTEND_TESTING_GUIDE.md), [FINAL_UI_UX_ACCEPTANCE_REPORT.md](FINAL_UI_UX_ACCEPTANCE_REPORT.md), [CANDIDATE_PORTAL.md](CANDIDATE_PORTAL.md), and `reports/ui_ux_final_verification_v1.json`.

The project is not claimed production-ready. Three npm audit findings remain pending safe Next 16/PostCSS and Zod 4 major migrations; scikit-learn serialization warnings remain; cross-browser/device/load/penetration/deployment checks are pending. Phase 14I local technical acceptance is complete for the academic prototype, while independent evaluation and production qualification remain pending.

## Phase 13I final UI/UX acceptance

Phase 13I-H completed the final local UI/UX and functional acceptance. The verification used fictional data, Chromium 140.0.7339.186, frontend port 13000, backend port 18000, and the isolated `cv_analyzer_test` database. It verified the public landing/authentication surfaces, all three portals, AI visualizations, dashboards, reports, responsive widths, themes, reduced motion, mobile navigation focus, role/privacy boundaries, and sanitized AI limitation language. Evidence is in [FINAL_UI_UX_ACCEPTANCE_REPORT.md](FINAL_UI_UX_ACCEPTANCE_REPORT.md), [UI_UX_COMPLETION_REPORT.md](UI_UX_COMPLETION_REPORT.md), `reports/ui_ux_final_verification_v1.json`, `reports/core_feature_acceptance_matrix_v2.json`, and `samples/screenshots/phase13i_h/manifest.json`.

## Phase 14H experimental core-AI frontend integration

Phase 14H-2 adds opt-in frontend previews for the isolated experimental screening, integrity and ranking services. Candidate and employer previews use authorized same-origin BFF requests and render actual evidence, unavailable values, review-required states and sanitized provenance. They do not replace the existing workflows, create hiring probabilities, produce fraud verdicts or automatically reject candidates. Administrator monitoring remains metadata-only.

Run the focused fictional browser verification from `frontend/` with the isolated test database:

```powershell
$env:PHASE14H2_EXPERIMENTAL = "1"
npx.cmd playwright test tests/phase14h2.spec.ts
```

The local Phase 14H-2 run passed 3/3 tests on ports 13000/18000. Evidence is in [ADVANCED_AI_FRONTEND_INTEGRATION_V1.md](ADVANCED_AI_FRONTEND_INTEGRATION_V1.md), [EXPERIMENTAL_DASHBOARD_VERIFICATION_V1.md](EXPERIMENTAL_DASHBOARD_VERIFICATION_V1.md), the two Phase 14H-2 reports under `reports/`, and `samples/screenshots/phase14h2/manifest.json`. This remains Chromium-only local integration evidence; independent evaluation and production qualification are pending.

## Phase 14I final acceptance

The local academic prototype has completed final technical acceptance for supported workflows. See [FINAL_PROJECT_ACCEPTANCE_REPORT.md](FINAL_PROJECT_ACCEPTANCE_REPORT.md), [FINAL_TECHNICAL_DOCUMENTATION.md](FINAL_TECHNICAL_DOCUMENTATION.md), [FINAL_AI_MODEL_INVENTORY.md](FINAL_AI_MODEL_INVENTORY.md), [FINAL_SYSTEM_ARCHITECTURE.md](FINAL_SYSTEM_ARCHITECTURE.md), [ACADEMIC_DEMONSTRATION_GUIDE.md](ACADEMIC_DEMONSTRATION_GUIDE.md), and [PROJECT_LIMITATIONS_AND_FUTURE_WORK.md](PROJECT_LIMITATIONS_AND_FUTURE_WORK.md). The exact acceptance evidence is in `reports/final_project_acceptance_v1.json`, `reports/final_feature_acceptance_matrix_v3.json`, `reports/final_security_verification_v1.json`, `reports/final_performance_verification_v1.json`, and `reports/final_browser_acceptance_v1.json`.

## Phase 15F final UI/UX acceptance

The final local UI/UX pass covered 32 supported routes with fictional browser fixtures, Chromium, frontend port 13000, backend port 18000 and `cv_analyzer_test`. It produced 40 SHA-256-verified screenshots under `samples/screenshots/phase15f/`, an acceptance matrix, accessibility verification and measured local performance observations. The only application polish was fine-pointer gating for landing hover transforms. See `FINAL_UI_UX_V3_ACCEPTANCE_REPORT.md`, `FINAL_DESIGN_SYSTEM_V3.md`, `FINAL_APPLICATION_VISUAL_AUDIT.md`, `FINAL_ACCESSIBILITY_VERIFICATION.md`, `FINAL_FRONTEND_PERFORMANCE_REPORT.md` and `FINAL_ACADEMIC_DEMO_GUIDE_V2.md`. This remains local academic demonstration evidence, not production readiness or independent AI validation.

## Phase 16A-1 cloud database preparation

Supabase migration preparation is documented in [CLOUD_DATABASE_MIGRATION_PLAN_V1.md](CLOUD_DATABASE_MIGRATION_PLAN_V1.md), [SUPABASE_SCHEMA_COMPATIBILITY_V1.md](SUPABASE_SCHEMA_COMPATIBILITY_V1.md), [CLOUD_DATABASE_SECURITY_PLAN_V1.md](CLOUD_DATABASE_SECURITY_PLAN_V1.md), and [CLOUD_DATABASE_ROLLBACK_PLAN_V1.md](CLOUD_DATABASE_ROLLBACK_PLAN_V1.md). The local-only preparation command is:

```powershell
.\.venv\Scripts\python.exe -m scripts.prepare_cloud_migration
```

It creates a schema-only cloud handoff under `evaluation/cloud_migration/`, sanitized reports under `reports/`, and an ignored local backup under `.tmp/phase16a1-backup/`. It never connects to Supabase. Keep `DATABASE_TARGET=local` until a later phase is explicitly approved. The cloud template is [`.env.cloud.example`](.env.cloud.example); it contains placeholders only. A clean-database Alembic history issue is documented and must be resolved before any cloud migration.

Phase 16A-3 adds secure, opt-in FastAPI cloud database integration controls. See [CLOUD_DATABASE_CONNECTION_GUIDE_V1.md](CLOUD_DATABASE_CONNECTION_GUIDE_V1.md) for configuration and verification. Cloud mode requires an exact Supabase connection string or explicit connection fields, a trusted CA certificate, `sslmode=verify-full`, and the scoped runtime role. Keep `DATABASE_TARGET=local` for normal development. No cloud connection or mutation is performed automatically.
