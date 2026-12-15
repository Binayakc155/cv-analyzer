# Project Context

## Frontend foundation — Phase 13A

Phase 13A adds a separate `frontend/` Next.js App Router project with strict TypeScript, Tailwind semantic tokens, reusable accessible UI primitives, responsive candidate/employer/administrator shell layouts, light/dark themes, TanStack Query, and a contract-driven health API client. It does not implement authentication, role enforcement, feature workflows, or production deployment. Browser configuration is limited to the public API origin; secrets and tokens are not exposed or persisted.

## Environment recovery — Phase 13A2

The local development environment uses PostgreSQL 19 on port 5432 and the scoped `cv_analyzer_app` role. The local `.env` retained `TEST_DATABASE_URL` while `DATABASE_URL` was empty. In non-production only, `app/config.py` derives the application database path from the test URL and `APP_DATABASE_NAME`/`cv_analyzer`; production requires an explicit `DATABASE_URL`. This fallback does not print or persist credentials and does not reset or modify databases.

## Product

The CV Analyzer is an AI-assisted resume analysis and screening system. It supports resume parsing, information and skill extraction, resume/JD matching, scoring, candidate retrieval and ranking, inconsistency review, job recommendations, skill-gap analysis, learning roadmaps, and dashboard/report generation.

## Research-selected techniques

- Parsing: PyPDF and python-docx.
- Information extraction: constrained BERT NER, Viterbi decoding, and regex.
- Skills: taxonomy, contextual extraction, and normalization.
- Matching: BERT cross-encoder and contextual BERT; Sentence-BERT representations.
- Retrieval/ranking: fine-tuned SBERT with FAISS and neural pointwise ranking.
- Inconsistency review: rule-based validation; autoencoder is experimental.
- Recommendations: 25% skill similarity and 75% rescaled frozen SBERT similarity.
- Skill gaps: contextual BERT possession and requirement classifiers.
- Learning: curated skill knowledge graph and prerequisite ordering.

Other experiments include Logistic Regression, SVM, Random Forest, Decision Tree, XGBoost, Isolation Forest, Ridge Regression, CRF, BiLSTM-CRF, Siamese BiLSTM, LightGBM LambdaMART, and Histogram Gradient Boosting.

## Planned backend

Python, FastAPI, Pydantic, PostgreSQL, SQLAlchemy, Alembic, JWT, PyTorch, Transformers, Sentence Transformers, scikit-learn, FAISS, and pytest. Development is CPU-first and Docker support is deferred.

## Database architecture — Phase 12C

The persistence layer uses SQLAlchemy 2.x, Alembic, and Psycopg 3 with PostgreSQL as the target database. ORM models cover users, candidate/employer profiles, resumes, extraction and skill evidence, jobs, applications, model outputs, ranking, anomaly review, recommendations, skill gaps, learning roadmaps, reports, audit logs, and hashed refresh sessions. Large resume binaries and model checkpoints remain outside the database behind controlled storage references.

## Inconsistency review — Phase 12H

Phase 12H reuses `models/anomaly_final_v1/inference.py` and its local autoencoder artifacts. Rule-based chronology validation is primary; the autoencoder is experimental and supplementary. Results are evidence observations requiring human review, with no fraud probability, rejection action, ranking penalty, or claim of verified employment history. Employer access requires an active application explicitly sharing the resume.

## Job recommendation — Phase 12I

Phase 12I reuses the selected recommendation hybrid: frozen SBERT semantic similarity rescaled to `[0, 1]` at 75% and weighted skill matching at 25%, with local FAISS indexing for the published PostgreSQL catalog. Scores are relevance signals only. Candidate recommendation data remains private, stale versions are tracked, and no recommendation uses inconsistency flags as a penalty.

## Skill gaps and learning roadmap — Phase 12J

Phase 12J reuses the selected context-aware BERT skill-gap engine and 18-skill curated prerequisite graph. The model remains `prototype_only` and `qualified: false` because the recorded synthetic quality gates failed. Candidate confirmations are separate self-reported records; only confirmed learning needs generate roadmap stages. Roadmap progress does not verify mastery, alter resume evidence, ranking, recommendations, or match scores.

## Dashboard and reporting — Phase 12K

Phase 12K adds role-scoped SQL dashboards and private JSON/PDF/CSV reports. Reports are stored outside PostgreSQL with UUID references, SHA-256 metadata, source versions, authorization scope, and stale state. Report generation does not load ML models. Employer analytics exclude candidate-private learning and recommendation content; all outputs remain review-required research-system evidence.

## Source of research artifacts

## Backend integration and frontend readiness — Phase 12L

Phase 12L preserves the local CPU-first prototype architecture and adds production-configuration guardrails, end-to-end workflow verification, model checksum/runtime audits, performance measurements, security documentation, OpenAPI export, and frontend integration contracts. The ten core features remain review-required research features; skill-gap output remains `prototype_only` and `qualified: false`. Phase 13A/13B frontend work is implemented locally; later frontend phases remain deferred.

## Source of research artifacts

The original Colab/Drive project is expected at `/content/drive/MyDrive/CV_Analyzer` in Google Colab. No Drive artifacts were available in the local workspace during Phase 12A. The audit script in `scripts/audit_model_artifacts.py` scans that path without downloading or modifying files.

## Resume processing — Phase 12E

Candidate-owned PDF, DOCX, and TXT uploads use UUID storage names, SHA-256 duplicate detection, bounded parsing, and the existing offline constrained BERT NER plus regex pipeline. Extraction is lazy, CPU-only, bounded to one local concurrent job, persisted with text/provenance/timing, and always marked for human review. OCR, antivirus scanning, and production parser isolation are deferred.

Phase 12F adds the verified local 276-skill/306-alias taxonomy, context-sensitive possession handling, employer-owned job lifecycle, conservative JD requirement extraction, and review-required resume–JD analysis using frozen SBERT plus original/context-aware BERT models. Weighted scoring and ranking remain Phase 12G.

## Frontend authentication — Phase 13B

The Next.js frontend now includes a professional public landing page and same-origin authentication BFF. Candidate/employer registration, login, session restoration, refresh rotation, logout, logout-all, supported profile updates, and password change call the existing FastAPI contract. Access and refresh JWTs are HttpOnly cookies; CSRF is checked for cookie-authenticated mutations; middleware verifies protected page roles with FastAPI `/api/v1/auth/me`. No browser token storage exists. Email verification, password reset, Playwright coverage, and production deployment hardening remain deferred.

## Candidate portal — Phase 13C

The candidate portal uses TanStack Query and a strict same-origin `/api/backend/[...path]` BFF allowlist. The BFF forwards server-held bearer credentials to candidate-safe FastAPI paths, checks CSRF for state-changing requests, supports authorized downloads, and refreshes sessions for idempotent reads. Candidate pages use actual dashboard, resume, extraction, skill, published-job, matching, recommendation, application, anomaly, skill-gap, roadmap, and report contracts. FastAPI remains authoritative for ownership, sharing, and published-job authorization. Empty data is represented as empty or unavailable; no frontend statistics or model outputs are fabricated.
## Phase 13D employer integration

The employer portal uses `frontend/src/lib/api/employer.ts`, `frontend/src/components/employer/employer-portal.tsx`, and the same-origin BFF. Employer access is scoped to employer-owned jobs and active submitted applications. Application-scoped resume routes in `app/api/routes/applications.py` expose only shared resume metadata, extraction, and controlled download after authorization. Candidate-private recommendations, skill gaps, roadmaps, and unrelated private reports remain unavailable.
## Phase 13E administrator portal and system monitoring

The administrator portal is operational-only. It exposes actual aggregate dashboard metrics, account search/filter/status actions, live service/database/migration checks, sanitized model registry/runtime metadata, bounded audit-log summaries, and operational-only reports. It does not expose private candidate content, credentials, tokens, model weights, or unrestricted proxy paths. User status changes preserve self-disable and last active administrator safeguards and write minimal audit events. Model monitoring preserves the 13/13 historical offline runtime result, research-prototype qualification, scikit-learn compatibility warning, and `skill_gap_qualified: false`; it does not load models or claim production accuracy/fairness.
## Phase 13F AI visualizations and explainable interfaces

Phase 13F adds shared, schema-driven visualization components under `frontend/src/components/visualizations/`. Candidate views render authorized extraction entity spans, skill evidence, null-aware match breakdowns, recommendation evidence, neutral employment timelines, skill-gap comparisons with the four supported confirmation decisions, and candidate-reported roadmap sequences. Employer ranking uses searchable/filterable results while preserving experimental, evidence-review, not-reranked, and withdrawn states. Administrator model monitoring shows sanitized component architecture/version/runtime evidence from the recorded report, labels the fictional runtime dataset and unverified real-world performance, and preserves `skill_gap_qualified: false`. No model is loaded to render a page, no SHAP/LIME explanation is claimed, and no visualization changes backend authorization or scoring.

## Phase 13G advanced dashboards and professional reports

Phase 13G extends the existing dashboard endpoints with deterministic persisted aggregates for candidate skills/applications/roadmaps/reviews, employer jobs/applications/ranking/report activity, and administrator operational roles/status/reports/audit summaries. Optional UTC filters are recorded; historical trends, conversion rates, proficiency, hiring probabilities, and infrastructure telemetry are not inferred. Shared Recharts panels provide visible table alternatives and explicit empty/unavailable states.

The report service now emits branded JSON/PDF/CSV documents with report metadata, source provenance, generation time, human-review language, limitations, structured wrapped PDF tables, repeating headers, page numbers, Unicode-safe font selection where available, and existing CSV formula neutralization. Every report read/download/delete still rechecks owner/role/application authorization. Phase 13G does not load models or change model artifacts, scoring, skill-gap qualification, or portal authorization.

## Phase 13H final frontend integration

Phase 13H adds a Playwright 1.55.1 Chromium harness with dedicated frontend/backend ports, isolated fictional PostgreSQL fixtures, responsive overflow and accessible-control checks, secure-cookie/open-redirect checks, candidate/employer/administrator route coverage, real API-backed feature workflows, screenshot evidence, and temporary PDF visual rendering. The final suite passed 6/6 tests. Browser pages remain presentation/integration clients: FastAPI authorization, BFF allowlists, CSRF, model inference, scoring, review states, and privacy boundaries remain authoritative in the backend.

Phase 13H evidence is recorded in `reports/frontend_final_verification_v1.json`, `reports/browser_testing_verification_v1.json`, `reports/core_feature_acceptance_matrix_v1.json`, and `reports/frontend_performance_verification_v1.json`. The local prototype is not production-ready: npm audit retains three findings requiring major upgrades, scikit-learn serialization warnings remain, and cross-browser/device/load/penetration/deployment checks are pending.

## Phase 13I final UI/UX acceptance

Phase 13I-H completed local final acceptance without adding features or changing backend contracts. The final suite passed 14/14 Playwright tests and 40/40 backend tests against isolated `cv_analyzer_test`; the 36-route production build, compilation, pip check, JSON validation, secret scan, health endpoints, and screenshot checksums passed. Final screenshots cover public authentication, candidate AI workflows, employer recruitment workflows, administrator operational views, light/dark themes, and mobile navigation. Core feature status and limitations are recorded in `reports/core_feature_acceptance_matrix_v2.json` and `FINAL_UI_UX_ACCEPTANCE_REPORT.md`. Formal WCAG, cross-browser/device, load, penetration, OCR, antivirus/parser isolation, worker deployment, and production-readiness work remains for a future phase.

## Phase 14C-3 bounded AI research data preparation

The research scope is temporarily frozen to advanced CV screening and CV integrity/contradiction detection. Phase 14C-3 acquired and checksum-verified a bounded O*NET 31.0 reference bundle (8 official CSV tables, 36,081,902 raw bytes) and prepared 1,016 occupation-centered records for occupational context. It also generated a 16-record fictional CV integrity pilot with exact evidence offsets and explicit `human_label: false` and `evaluation_eligible: false` provenance. The official SNLI transfer-sample acquisition script is ready, but its endpoint timed out before any bytes were received. No model training, comparison, checkpoint change, API change, frontend change or database change was performed. Historical Google Drive research provenance and independent human-labelled screening/integrity evaluation data remain unresolved.

## Phase 14C-4 bounded development experiments

Phase 14C-4 acquired a small MIT-licensed public synthetic resume/job reference, prepared 10,118 leakage-aware screening pairs and 5,000 fictional integrity cases, and ran CPU-only TF-IDF, structured-feature, cosine and deterministic-rule baselines. Results are recorded in `reports/core_ai_development_experiments_v1.json`; datasets and checkpoints are isolated under `evaluation/phase14c4/`. Every record remains synthetic and evaluation-ineligible. Screening splits have zero candidate/job leakage; integrity splits have zero document-group leakage. The perfect integrity ML scores are treated as template-shortcut evidence, not quality evidence. Existing BERT/SBERT/FAISS/ranking artifacts were inspected but not loaded or modified, and no new model is integrated into the application.

## Phase 14I final acceptance

Phase 14I closes local technical acceptance for the academic prototype. The supported candidate, employer and administrator workflows, original AI/ML components, PostgreSQL integration, protected reporting, frontend browser evidence and opt-in Phase 14H research previews are documented in the final acceptance reports. The project remains explicitly non-production: independent human-labelled evaluation is pending, experimental models remain `production_qualified=false`, and no hiring probability, fraud verdict or automatic rejection is produced.

## Phase 15F final UI/UX acceptance

Phase 15F completed the final local visual acceptance pass across 32 supported public, authentication, candidate, employer and administrator routes. The dedicated Playwright route sweep uses fictional fixtures, Chromium, frontend port 13000, backend port 18000 and `cv_analyzer_test`; it records 40 hashed screenshots under `samples/screenshots/phase15f/`. The only runtime polish change is fine-pointer gating for landing hover transforms. See `FINAL_UI_UX_V3_ACCEPTANCE_REPORT.md`, `FINAL_APPLICATION_VISUAL_AUDIT.md`, `FINAL_ACCESSIBILITY_VERIFICATION.md`, `FINAL_FRONTEND_PERFORMANCE_REPORT.md`, `FINAL_ACADEMIC_DEMO_GUIDE_V2.md` and the four Phase 15F JSON reports. Formal WCAG, cross-browser/device, load, penetration, production and independent AI validation remain pending.

## Phase 16A-1 cloud database migration preparation

Phase 16A-1 prepares a future Supabase migration without activating cloud access. The verified local PostgreSQL 19.0 database uses the scoped `cv_analyzer_app` role, contains 21 application tables plus Alembic metadata, and is at revision `20261208_09`. The schema snapshot, compatibility analysis, security baseline, rollback plan, local backup checksums, and cloud handoff reports are under `evaluation/cloud_migration/`, the root Phase 16A-1 documents, and `reports/`. Local/test database target selection is now explicit and remote test URLs are rejected by the test guard. Cloud migrations remain approval-gated and the local `.env` remains the active runtime configuration.

Static analysis found a historical Alembic clean-database issue: the initial revision creates current ORM metadata while later revisions add already-present columns. This is recorded as a blocker; no existing migration, schema, model artifact, API contract, or cloud project was changed. Supabase connection guidance follows the reviewed official direct/session/transaction pooling and TLS documentation. Authentication migration, cloud role provisioning, RLS policy activation, data migration, and cutover remain deferred.

## Phase 16A-3 secure FastAPI Supabase integration

The application now has explicit fail-closed local, isolated-test, and opt-in cloud database target handling, bounded SQLAlchemy pooling, password-safe engine construction, and mandatory trusted-CA `verify-full` TLS for cloud mode. Approval-gated provisioning, read-only schema verification, and rollback-only smoke-test scripts are under `scripts/`. No cloud connection or mutation was performed because the exact Supabase connection details, CA certificate, runtime password, and administrative access were not configured locally. Local PostgreSQL, API contracts, ORM models, migrations, AI artifacts and frontend behavior remain unchanged.
