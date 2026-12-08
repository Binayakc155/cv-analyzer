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
