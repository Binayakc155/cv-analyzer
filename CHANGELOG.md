# Changelog

## 2026-12-18 — Candidate screening ranking workflow

- Added employer confirmation controls for extracted job requirements.
- Passed confirmed requirements into the existing ranking artifacts without
  bypassing resume-evidence review gates.
- Added ranked-versus-review-only screening sections, sorting controls,
  candidate evidence summaries and aligned report ordering.
- Added focused evidence-gating regression tests and regenerated the OpenAPI
  contract.

## 2026-12-17 — Phase 17D blocker-resolution continuation

- Fixed the isolated merge rehearsal's JSONB adaptation failure by adding the
  shared `scripts/phase17d_migration_adapters.py` Psycopg `Jsonb` adapter and
  routing `jobs.extraction_data` through it. Added adapter regression tests and
  made the approval-gated production package validate the same shared path.
- Added explicit RLS policy-count reconciliation. The snapshot/cloud evidence
  discrepancy remains a NO-GO blocker; no generic policies or production RLS
  changes were introduced.
- Recorded the authorized read-only production conflict scan: zero primary-key
  overlaps and zero unique-key overlaps; no production mutation occurred.
- Added `scripts/phase17d_merge_rehearsal.py` for a disposable PostgreSQL 17
  host-side rehearsal of the 20261211_10 baseline, additive
  `email_auth_tokens` reconciliation, explicit UUID identity mapping,
  transactional conflict rejection and idempotent repeat behavior.
- Added regression coverage for randomized pg_dump restriction guards and
  loopback-only rehearsal configuration. Focused regression tests and offline
  package validation pass. Production remains NO-GO pending the protected host
  rehearsal and unresolved security/storage decisions.
- Added `evaluation/cloud_migration/security_manifest_20261211_11.json`, the
  read-only `scripts/phase17d_security_manifest.py` cloud-catalog extractor,
  and the disposable PostgreSQL 17 security replay
  `scripts/phase17d_security_rehearsal.py`. The package now distinguishes the
  original and rehearsal project references and records the exact read-only
  rehearsal catalog: 24 RLS-enabled tables, 23 policies, 92 runtime table
  grants, zero Data API-role table grants, and the observed default ACLs.
  The replay supports catalog-listed Supabase-managed role dependencies while
  failing closed for unknown roles; only the authorized host replay remains
  required before the RLS parity blocker can close.

## 2026-12-17 — Phase 17C final readiness update

- Recorded the authorized host-reported PostgreSQL 19-to-17 restore as passed: exit code 0, PostgreSQL 17.12, 24 tables, 230 columns, 37 foreign keys, 92 indexes, 1,452 users, 2 identity mappings, checksum re-verification and disposable cleanup. The ACL-protected evidence remains host-scoped.
- Corrected the read-only production readiness collector to force `sslmode=verify-full` with the validated CA when the URI omits a TLS query parameter; explicit weaker modes remain rejected.
- Hardened the schema-definition comparator to remove randomized `\\restrict`/`\\unrestrict` dump guards, preserve `CREATE SCHEMA public`, handle concatenated guard lines, and distinguish four explicit `CREATE INDEX` statements from the catalog's constraint-backed index total. Added parser regression coverage; an authorized host rerun remains required.
- Added aggregate-only orphan identity diagnostics for provider, application role/status, and dependent-record counts without recording subjects or UUIDs. The known one-link orphan remains unchanged and excluded from migration. Production migration remains NO-GO pending the host reruns, provenance decisions, hosted configuration review, and server-key rotation.

## 2026-12-17 — Phase 17D production migration package

- Prepared a local-only migration manifest for all 1,452 application users and 24 source tables; no production connection or mutation was performed.
- Recorded storage integrity aggregates: 325 resume references with 253 missing files, 76 local resume files, 487 report references, and 511 local report files. No private paths, row values, credentials, or file contents were recorded.
- Added controlled account activation, package validation, plan-only execution, and rollback wrappers. Existing Auth users, identity mappings, disabled statuses, administrator boundaries, HttpOnly cookies, CSRF, RLS, and human-review controls remain preserved.
- Phase 17D remains **NO-GO** pending key rotation, conflict scanning, orphan disposition, missing-file resolution, hosted Auth/SMTP review, Storage approval, and separate production execution approval.

## Phase 17A.3 - Find Jobs and unified AI compatibility

- Added a unified candidate Find Jobs experience using actual published jobs and existing local AI APIs.
- Added filtering, recommendation refresh, compatibility breakdown, matched-skill evidence, skill-gap review, and explicit application actions.
- Preserved review-required/prototype limitations, application authorization, local authentication, PostgreSQL and model artifacts.
- Recorded browser-evidence limitations honestly; no cloud mutation or production claim was made.

## Phase 17A.4 - Candidate application management

- Added actual-data application tracking with counts, search, status filters, details and candidate-authorized withdrawal.
- Preserved existing ownership, active-sharing revocation and local PostgreSQL behavior.
- Added explicit unavailable states for application fields not exposed by the current backend contract; no scores, history or employer data were fabricated.
- Recorded automated verification results and browser-evidence limitations.

## Phase 17B.1 - Organization Portal and Recruitment Dashboard

- Transformed employer-facing terminology and navigation into an Organization Portal and Recruitment Workspace.
- Added an actual-data Recruitment Dashboard with vacancy, application, screening, integrity and quick-action sections.
- Preserved internal employer authorization, existing routes/APIs, local PostgreSQL/JWT authentication and model artifacts.
- Recorded browser acceptance as pending because no isolated fictional organization Playwright run was completed.

## Phase 17B - Complete organization portal integration

- Simplified primary organization navigation and redirected the organization root to Manage Jobs.
- Integrated existing job requirement, applicant, screening, integrity and report workflows without changing database schema or model artifacts.
- Preserved employer ownership, authorized resume sharing and human-review safeguards.
- Recorded automated verification and the remaining browser-acceptance limitation.

## Phase 18A - Employee portal AI results redesign

- Reworked screening and resume-integrity surfaces around actual recruitment results instead of raw technical controls.
- Added authorized screening and integrity report download actions.
- Preserved local authentication, PostgreSQL ownership boundaries, models and human-review safeguards.
- Recorded browser and screenshot acceptance as pending.

## Phase 17A.2 - Resume Intelligence UI

- Connected resume upload to the existing extraction and skill-extraction workflow.
- Hardened resume deletion around application-history foreign-key protection.
- Added Resume Intelligence implementation and verification reports.

## Phase 17A.1 - Candidate dashboard simplification

- Simplified the candidate dashboard around resume readiness, job discovery and application tracking.
- Removed technical charts and research-oriented summaries from the dashboard surface without deleting underlying functionality.
- Preserved actual API values, ownership boundaries and explicit unavailable states.

## Phase 17A - Candidate portal simplification

- Reduced candidate primary navigation to five modules: Dashboard, My Resume, Find Jobs, My Applications and My Profile.
- Preserved legacy candidate analysis routes and existing local AI/API behavior for backward compatibility.
- Added Phase 17A feature, AI mapping and verification reports.

## Phase 16D - Google OAuth implementation

- Added an opt-in Supabase Google OAuth PKCE flow with callback-scoped HttpOnly state/verifier cookies and the existing BFF session/CSRF boundaries.
- Added candidate-only Google identity onboarding keyed by provider subject; existing application emails are rejected rather than auto-linked and OAuth cannot assign employer or administrator roles.
- Added an ignored cloud-demo environment template and exact callback URL: `http://127.0.0.1:13002/auth/callback`, leaving the offline demo on port 13001.
- Live provider consent and cloud-demo regression remain pending external browser verification; local authentication remains unchanged.
- Google OAuth is now suspended by configuration; the cloud demo uses Supabase email/password authentication instead.
- Added verified-email candidate onboarding, duplicate protection and a separate `start_cloud_demo.ps1` launcher on port 13002.

## Phase 16C-1/16C-2 - Local email verification and password recovery

- Researched current Supabase email confirmation, recovery, PKCE, redirect, template, SMTP and rate-limit behavior using official documentation; no cloud Auth setting was changed.
- Added opt-in local email verification and password recovery with hashed single-use tokens, expiry, per-address throttling, generic recovery responses and refresh-session revocation after reset.
- Added a server-only mock/SMTP delivery boundary; mock delivery remains the default and no provider credential or real mailbox was used.
- Added CSRF-protected BFF routes and responsive confirmation, resend, forgot-password and reset-password pages without redesigning other application surfaces.
- Applied local Alembic `20261211_11`; cloud migration remains deferred to the explicitly gated email-acceptance phase.
- Verification: 68 backend tests passed, focused mocked email acceptance passed, frontend typecheck/lint/build passed, `pip check` and `git diff --check` passed. Live email delivery, provider setup and clean browser regression remain pending external approval and a clean dedicated test server.

## Phase 16B-3 - Supabase authentication integration acceptance

- Replaced the failing hidden-input credential flow with an ignored `.env.cloud.auth-admin` workflow supporting `sb_secret_...` and legacy `service_role` keys without printing or persisting credentials in tracked files.
- Added the missing `cryptography` dependency required for PyJWT asymmetric JWT verification.
- Corrected isolated BFF acceptance handling for server-only key fallback, post-login CSRF rotation, same-origin `Origin` headers, cookie replacement and already-revoked logout responses.
- Live acceptance passed for five fictional Auth accounts: Admin credential validation, runtime CRUD/RLS/FK/unique rollback, JWT verification, identity mapping, disabled/unmapped rejection, refresh rotation, logout, role authorization, cross-account prevention and Next.js BFF checks.
- Cleanup passed: all fictional Auth users and application fixtures removed, sessions revoked, temporary admin credential file removed, no credentials recorded.
- Final local verification passed: backend 67 tests, focused authentication 8 tests, frontend typecheck, ESLint, `pip check`, PowerShell syntax parsing and `git diff --check`. Four pre-existing scikit-learn serialization warnings remain documented. Production Auth cutover remains deferred; local authentication remains the default.

## Phase 16A-3 - Secure FastAPI Supabase integration

- Added explicit local, isolated-test, and opt-in cloud database target selection.
- Added bounded SQLAlchemy pooling, timeouts, pre-ping, recycling, password-safe URL handling, and mandatory `verify-full` cloud TLS with a trusted CA.
- Added approval-gated runtime-role provisioning, read-only cloud schema verification, and rollback-only fictional smoke-test scripts.
- Added an interactive secret-safe cloud setup wrapper with hidden administrator password input, ignored runtime-password storage, and exact session-pooler fallback prompting after direct IPv6 connectivity failure.
- Added cloud connection, security, schema-equivalence, rollback, and deferred account-migration documentation.
- Completed Supabase session-pooler integration with verified TLS, scoped runtime-role provisioning, schema equivalence, RLS/grant checks, rollback-only CRUD, and FastAPI startup verification.
- Added URI-file setup via `setup_supabase_uri.ps1`; the ignored administrator URI is removed after provisioning and the generated runtime password remains only in ignored `.env.cloud.runtime`.
- Corrected PostgreSQL `ALTER ROLE` password composition and Supavisor custom-role usernames (`cv_analyzer_app.<project-ref>`). No administrator password, account data, resume data or model artifact was migrated.
- Full local backend regression passed (59 tests) with six pre-existing scikit-learn serialization-version warnings. The known clean-database Alembic duplicate-column history issue remains unresolved.

## Phase 15F - Final premium UI/UX acceptance and application polish

- Audited all 32 supported public, authentication, candidate, employer and administrator routes with fictional isolated fixtures.
- Scoped landing hover transforms and arrow movement to fine pointers; no new product behavior or unsupported feature was introduced.
- Added dedicated route acceptance and navigation timing Playwright tests, 40 hashed screenshots, a route matrix and final accessibility/performance reports.
- Normal browser coverage after Phase 15F additions passed 24 tests with 3 explicit experimental skips and 0 failures; the separate opt-in experimental suite passed 3/3.
- Documented actual local Chromium timings, accessibility limits, design-system foundations, final acceptance status and the academic demonstration sequence.
- No backend, database, model artifact, model registry, API contract, authorization rule or dependency change was made. No production-readiness claim is made.

## Phase 16A-1 - Supabase cloud database migration preparation

- Prepared the local project for a future Supabase database migration without connecting to or mutating the cloud project.
- Added `scripts/prepare_cloud_migration.py`, `CLOUD_DATABASE_MIGRATION_PLAN_V1.md`, `SUPABASE_SCHEMA_COMPATIBILITY_V1.md`, `CLOUD_DATABASE_SECURITY_PLAN_V1.md`, and `CLOUD_DATABASE_ROLLBACK_PLAN_V1.md`.
- Generated `evaluation/cloud_migration/schema_v1.sql`, `evaluation/cloud_migration/security_v1.sql`, `reports/cloud_database_preparation_v1.json`, `reports/cloud_schema_inventory_v1.json`, and `reports/local_database_backup_verification_v1.json` from the live local schema.
- Added explicit database-target guardrails, cloud TLS/migration approval settings, `.env.cloud.example`, and a pytest guard that rejects remote test databases. The local `.env` and local PostgreSQL runtime remain unchanged.
- Verified PostgreSQL 19.0, 21 application tables, Alembic `20261208_09`, ORM/schema agreement, backup readability, and static PostgreSQL 17.12 compatibility. Documented the duplicate-column risk in the historical clean-database Alembic chain as a blocker for Phase 16A-2.

## Phase 15E - Premium administrator workspace redesign

- Added an administrator-only operations workspace with Workspace, Infrastructure, Governance and Account navigation groups across the seven supported administrator routes.
- Added actual overview presentation for role counts, active/disabled accounts, platform footprint, current system readiness, bounded audit activity and privacy boundaries.
- Added scoped administrator styling for the shell, page hierarchy, tables, forms, model transparency, mobile drawer, light/dark themes and reduced-motion behavior.
- Added Phase 15E Playwright coverage, 17 screenshot files and SHA-256 manifest evidence under `samples/screenshots/phase15e/`.
- Focused administrator browser verification passed 1/1; full frontend regression passed 22 with 3 explicit experimental skips and 0 failures; backend pytest passed 44 with six known scikit-learn serialization warnings.
- Typecheck, ESLint, Next production build (36 routes), compilation, virtual-environment `pip check` and `git diff --check` passed.
- No backend, database, model artifact, API contract, authorization rule or dependency change was made. No production-readiness claim is made.

## Phase 15D - Premium employer workspace redesign

- Added an employer-only premium workspace shell with grouped navigation for Overview, Recruitment, Insights & reports and Account while preserving all eight supported employer routes.
- Added scoped employer styling for page hierarchy, active navigation, context notices, persisted metrics, tables, forms, review states, light/dark themes, mobile navigation and reduced-motion behavior.
- Added a focused Playwright acceptance test, fictional before/after screenshot evidence and SHA-256 manifest under `samples/screenshots/phase15d/`.
- Focused employer browser verification passed 1/1; full frontend regression passed 21 with 3 explicit experimental skips and 0 failures; backend pytest passed 44 with six known scikit-learn serialization warnings.
- Typecheck, ESLint, Next production build (36 routes), compilation, virtual-environment `pip check` and `git diff --check` passed.
- No backend, database, model artifact, API contract, authorization rule or dependency change was made. No production-readiness claim is made.

## Phase 15C - Premium candidate workspace redesign

- Added a candidate-only premium workspace shell with grouped navigation for Workspace, Opportunities, Career growth and Account while preserving all existing route contracts.
- Refined candidate page hierarchy, active navigation, evidence/review notices, cards, forms, upload surfaces, tables, light/dark themes, responsive layout and reduced-motion behavior without changing backend or AI behavior.
- Added Phase 15C before/after fictional screenshot evidence, SHA-256 manifest, design specification, acceptance report and JSON verification report.
- Focused candidate browser verification passed 1/1; final full browser regression passed 20 with 3 explicit experimental skips and 0 failures; backend pytest passed 44 with six known scikit-learn serialization warnings.
- Updated the existing candidate navigation assertion to match the intentional Phase 15C group naming; no assertion coverage was removed.
- Hardened the fictional Playwright registration helper for the existing account-created/sign-in fallback and retry timing observed during isolated browser setup.
- No backend, database, model artifact, API contract, `MODEL_REGISTRY.json` or dependency changes were made.

## Phase 15B - Premium login and sign-up redesign

- Added a premium, responsive auth shell and role selection flow for login and candidate/employer registration.
- Added accessible labels, keyboard-visible focus states, password-manager autocomplete, client/server error presentation, light/dark theme support and reduced-motion handling.
- Preserved BFF, CSRF, JWT/HttpOnly-cookie sessions, role redirects, registration payloads, duplicate/disabled-account behavior and administrator provisioning boundaries.
- Added Phase 15B Playwright coverage and before/after fictional screenshot evidence. Focused verification passed 4/4; full frontend regression passed 19 with 3 explicit feature-gated skips and 0 failures.
- No backend, database, AI model, API contract or dependency changes were made.

## Phase 15A - Premium landing page redesign

- Rebuilt the public landing page as an independent, dark-first Linear-inspired product experience with a screening workspace hero and evidence-led product sections.
- Added fictional screening, integrity, provisional ranking, career journey, technology, responsible-AI, FAQ and CTA compositions while preserving human review and prototype limitations.
- Added responsive mobile navigation and viewport coverage at 1440, 1280, 768, 390 and 360 pixels; preserved theme, keyboard, focus and reduced-motion behavior.
- Added the Phase 15A Playwright test, before/after/reference screenshot evidence, design specification, acceptance report and JSON verification report.
- Full frontend regression completed with 15 passed, 3 explicit feature-gated skips and 0 failures across 18 tests. No backend, database, model, API contract or dependency changes were made.

## Phase 14I - Final project acceptance and academic demonstration

- Added final local acceptance report, feature matrix, model inventory, technical documentation, implementation-derived Mermaid architecture diagrams, academic demonstration guide and limitations/future-work guide.
- Added final security, performance, browser acceptance and project classification reports using existing verified evidence and fictional local workflows.
- Recorded the final local status as technically complete for supported academic demonstration workflows while keeping independent evaluation pending and experimental models unqualified.
- No model artifact, checkpoint, API contract, database schema, migration or `MODEL_REGISTRY.json` entry was modified.

## Phase 14H-2 - Advanced AI frontend and dashboard integration

- Added opt-in candidate screening and integrity previews, employer ranking and authorized integrity previews, and sanitized administrator experimental model metadata.
- Added typed experimental API clients, reusable evidence/result visualizations, exact same-origin BFF allowlist entries and fictional Playwright acceptance coverage.
- Captured six fictional desktop/mobile screenshots and documented null-aware scoring, review-required states, no-fraud-verdict behavior and independent-evaluation limitations.
- Verified 3/3 focused browser tests passed. No model artifact, registry, backend schema, database migration or scoring algorithm was changed.

## Phase 14H-1 - Controlled experimental core AI integration

- Added a separate frozen research-manifest registry with path containment and SHA-256 checkpoint verification. `MODEL_REGISTRY.json` and original checkpoints were not modified.
- Added opt-in, disabled-by-default experimental screening and integrity services with CPU-only offline loading, lazy initialization, bounded cache/concurrency, null-preserving explanations and graceful component fallback.
- Added authorization-scoped additive preview routes for candidate screening, employer active-application ranking and candidate/employer integrity review.
- Added fictional local-only verification and reports for screening, integrity and end-to-end safeguards. Actual experimental inference passed while remaining explicitly non-production and evaluation-incomplete.
- Documented resource measurements, warnings, research limitations and Phase 14H-2 deferral in `EXPERIMENTAL_CORE_AI_INTEGRATION_V1.md`, `EXPERIMENTAL_MODEL_CONFIGURATION_V1.md` and `PROJECT_STATUS.md`.

## Phase 14E

- Added isolated research-only `AdvancedCVIntegrityEngineV2` with claim contracts, offset-preserving extraction, bounded claim pairs, temporal and cross-section reasoning, knowledge references, weak document signals, hybrid review aggregation and abstention.
- Reused the unchanged chronology/autoencoder artifact through a research adapter; no original checkpoint, model registry entry, backend, frontend, API or database was modified.
- Added a 12-case fictional integrity challenge, dataset-quality/quarantine diagnostics, semantic/hybrid experiments, robustness/ablation reports, architecture compliance report and end-to-end verification report.
- Added a local-only fictional probe for the existing constrained NER pipeline; no NER artifact was changed or promoted.
- Recorded the actual template-family leakage blocker in the original 5,000-case corpus and kept all results synthetic and evaluation-ineligible.
- Explicitly blocked pretrained NLI comparison because no local eligible checkpoint or acquired NLI transfer sample was available; no automatic download or fabricated NLI result was used.

## Phase 14F-2

- Added isolated Phase 14F-2 integrity data augmentation, leakage validation, CPU baselines, local MiniLM fine-tuning, bounded DeBERTa-v3-small comparison, calibration, robustness, ablation and end-to-end research scripts.
- Corrected augmented-data duplicate leakage and reran dependent evidence against 448 corrected development records and a 32-record untouched synthetic final challenge.
- Saved a separate one-epoch CPU MiniLM checkpoint; preserved the Phase 14F-1 checkpoint, application artifacts and `MODEL_REGISTRY.json`.
- Added structured temporal/numeric reasoning and hybrid evidence aggregation that preserves offsets, provenance, review-required status, abstention and null fraud verdicts.
- Added the four Phase 14F-2 research documents, two Colab training templates, standalone ablation report and six focused tests.
- Recorded synthetic-only results and limitations explicitly. No fraud verdict, hiring probability, automatic rejection, application integration or production qualification was introduced.

## Unreleased

### Phase 14C-3

- Added a bounded, checksum-verified O*NET 31.0 occupational reference bundle and deterministic preparation pipeline.
- Added a fictional CV integrity development pilot, contradiction taxonomy and evidence-offset validator; all records remain synthetic and evaluation-ineligible.
- Added source manifests, readiness/inventory reports, resumable acquisition scripts and focused validation tests.
- Attempted the official SNLI transfer sample without receiving bytes because the endpoint timed out; no data or labels were fabricated.
- Documented that historical Drive provenance and independent human-labelled screening/integrity evaluation data remain unresolved; no training or application integration was performed.

### Phase 14C-4

- Acquired a bounded, hashed MIT-licensed synthetic resume/job reference and preserved source provenance.
- Added reproducible screening and integrity dataset preparation with candidate/job/document-group split controls, duplicate checks and synthetic-only provenance.
- Added CPU baseline training/evaluation scripts and isolated experimental checkpoints; no application model or artifact was overwritten.
- Recorded actual synthetic metrics, memory observations, unavailable XGBoost/LightGBM dependencies, and the integrity-template shortcut limitation.
- Kept existing BERT/SBERT/FAISS/ranking/autoencoder artifacts out of promotion and integration pending independent human-labelled evaluation.

### Phase 14C-2B

- Reviewed public screening-data candidates and recorded source approval, license, privacy, provenance and label-quality gates.
- Acquired only the official O*NET 31.0 occupation table (268,030 bytes) and prepared a deterministic 20-record unlabeled reference sample; no resume/JD data was downloaded.
- Added bounded O*NET acquisition, occupational-sample validation, checksum manifest and acquisition/readiness reports.
- Kept the occupational reference separate from synthetic development and independent evaluation; no model, API, backend, frontend or database changes were made.
- Left ESCO, Djinni and resume/JD matching sources gated pending explicit project, provider, privacy and/or license approval.

### Phase 12A

- Added initial backend structure and FastAPI health endpoint.
- Added environment-based configuration and dependency specifications.
- Added non-destructive Colab model artifact audit script.
- Added project context, status, registry, and development instructions.
- Fixed test execution on restricted Windows environments by disabling pytest cache writes and removing the temp-directory-dependent audit test fixture.
- Added isolated `.venv` setup documentation, VS Code interpreter settings, and Phase 12A2 Colab audit notebook.
- Replaced deprecated FastAPI `TestClient` usage with `httpx.ASGITransport`.

### Phase 12A3

- Added resumable, checksum-verified model artifact transfer tooling.
- Transferred and verified 71 approved artifacts, including skill-gap transitive dependencies.
- Added the final transfer verification report and updated the model registry.

### Phase 12B

- Added modular model registry, CPU device selection, thread-safe lazy loading, bounded caching, and infrastructure exceptions.
- Added isolated ML dependency specifications and installed the verified CPU-first stack only in `.venv`.
- Aligned Sentence Transformers to the saved artifact metadata version 5.7.0 after the initial runtime check exposed an incompatible package layout.
- Added offline runtime and dependency compatibility reports.
- Verified 13/13 planned component smoke cases with local artifacts and fictional inputs.
- Documented the scikit-learn 1.6.1 serialized-estimator warning observed under scikit-learn 1.8.0.

### Phase 12C

- Added PostgreSQL-oriented SQLAlchemy ORM models for 19 normalized tables.
- Added Alembic configuration, initial schema revision, repositories, Pydantic database schemas, transaction helpers, and fictional idempotent seed tooling.
- Added database readiness endpoint, schema documentation, Mermaid ER diagram, and optional PostgreSQL Docker Compose configuration.
- Installed SQLAlchemy, Alembic, and Psycopg only in the project virtual environment.
- Verified PostgreSQL 19.0 integration with application and isolated test databases, including migration lifecycle, constraints, CRUD, rollback, seed repeatability, and health checks.

### Phase 12D

- Added Argon2id password hashing, PyJWT access tokens, refresh-token rotation and replay detection.
- Added authentication, profile, and administrator account-status endpoints with role and ownership checks.
- Added hashed refresh-session persistence and Alembic revision `20261208_02`.
- Added controlled administrator creation, configurable CORS, authentication documentation, and verification reporting.
- Passed 13 real PostgreSQL authentication/authorization integration tests and 13 total project tests.

### Phase 12E

- Added secure candidate-owned PDF, DOCX, and TXT upload, controlled UUID storage, SHA-256 duplicate detection, download, listing, extraction, and deletion APIs.
- Added bounded document validation/parsing, scanned-PDF OCR-required status, extraction timing/memory provenance, and Alembic revision `20261208_03`.
- Reused the local constrained BERT NER and regex pipeline through lazy CPU loading; checkpoints were not modified or downloaded.
- Added parser, storage, ownership, duplicate, persistence, actual offline inference, and cleanup tests plus resume-processing documentation and verification reporting.

### Phase 12F

- Added idempotent synchronization of 276 canonical skills and 306 aliases from the verified local taxonomy.
- Added context-sensitive resume skill extraction, possession/negation/aspiration handling, employer-owned job lifecycle APIs, conservative JD requirement persistence, and candidate-only matching APIs.
- Reused frozen SBERT, original BERT, context-aware BERT, skill engine, and requirement classifier artifacts with offline local loading and bounded concurrency.
- Added match provenance/content versions and stale-result handling through Alembic revision `20261208_04`.
- Added skill extraction, job management, and resume matching documentation and verification reporting.

### Phase 14B

- Added a read-only research evidence recovery inventory and documented the Google Drive access blocker.
- Added screening and fake-CV detection literature reviews covering retrieval/ranking, NLI, contradictions, fairness, calibration, occupational taxonomies, and resume-authorship robustness.
- Added dataset discovery and model comparison inventories with source URLs, known size/license/access limitations, privacy risks, leakage controls, and suitability decisions.
- Added the proposed shared evidence/claim-graph architecture and gated experiment plan for future research.
- Added `reports/research_evidence_inventory_v1.json`, `reports/core_ai_literature_review_v1.json`, `reports/dataset_candidates_v2.json`, and `reports/model_candidates_v2.json`.
- No training, dataset download, dependency installation, model artifact modification, backend/frontend change, or next-phase implementation was performed.

### Phase 14C-1

- Added read-only Google Drive recovery diagnostics and documented the ordinary-user manual recovery procedure for the unresolved `Access is denied` blocker.
- Added an isolated `evaluation/phase14c1/` benchmark foundation for CV screening and CV consistency review, including versioned schemas, data dictionary, provenance/split manifest, fictional non-gold templates, validator, and focused tests.
- Added screening and consistency annotation guides with human-review, disagreement, missing-evidence, abstention, leakage, and frozen-test requirements.
- Added `reports/core_benchmark_readiness_v1.json` with actual recovery status and readiness gates.
- Focused validation passed: 2 tests passed; no data/model/dependency/application changes were made.

### Phase 14C-1B

- Performed targeted read-only local laptop recovery across the project, Downloads and Documents locations.
- Recovered 26 relevant research notebooks/documents into `evaluation/recovered_research/` without copying datasets, checkpoints, ZIP archives or private data.
- Added source/destination SHA-256 inventory and duplicate findings in `reports/local_research_inventory_v1.json`.
- Added `LOCAL_RESEARCH_RECOVERY_REPORT.md` and updated `DATA_PROVENANCE_REGISTER_V1.md` with the recovered evidence and remaining provenance gates.
- Confirmed the export plan remains `approved=false` and `runtime_verified=false`; no training, dependency installation, model change, backend/frontend change or Phase 14C-2 work was performed.

### Phase 14C-2A

- Added the advanced screening dataset plan, hard-negative strategy, and versioned schema aligned with the current matching, skill, requirement, scoring and ranking interfaces.
- Added a fictional, evaluation-ineligible 21-record pilot across relevance, skill possession, requirement priority and ranking tracks.
- Added dependency-free preparation tooling for normalization, exact/near-duplicate checks, grouping/leakage prevention, class distributions, label provenance and hard-negative tracking.
- Added `reports/screening_dataset_readiness_v1.json` and `evaluation/phase14c2/reports/pilot_preparation_v1.json`.
- Focused validation passed: preparation validation succeeded and 3 tests passed. No public data was downloaded, no model comparison/training occurred, and no application code changed.

### Phase 12G

- Added explicit resume-sharing candidate applications, employer application access, duplicate prevention, withdrawal, and ranking invalidation.
- Added original weighted match scoring with available-weight renormalization and review-required score breakdowns.
- Added authorized employer ranking with fine-tuned SBERT/FAISS retrieval, neural pointwise ranking, synthetic calibration provenance, bounded top-k, and abstention states.
- Added Alembic revision `20261208_05`, application/ranking tests, and scoring/ranking verification documentation.
- Preserved the scikit-learn serialization compatibility warnings observed when loading estimators created with version 1.6.1 under 1.8.0.

### Phase 12H

- Added conservative employment-record preparation and review-only inconsistency analysis using the original rule engine and optional experimental autoencoder.
- Added candidate-owned and explicitly shared employer anomaly endpoints, analysis history, stale-result versioning, provenance, evidence, timing, and review states.
- Added Alembic revision `20261208_06` and PostgreSQL migration downgrade/re-upgrade verification on the isolated test database.
- Added offline model, API persistence, ownership, and authorization tests. No model artifacts were modified.

### Phase 12I

- Added candidate-private published-job recommendation generation, filtering, pagination, deterministic top-k output, duplicate-description presentation handling, and closed-job invalidation.
- Reused the frozen SBERT/FAISS recommendation engine with the original 25% skill and 75% rescaled semantic fusion.
- Added Alembic revision `20261208_07` for recommendation run provenance, versions, ranks, and stale-state tracking.
- Added offline model, formula, PostgreSQL persistence, authorization, and regression tests. Personalized roadmaps remain deferred to Phase 12J.

### Phase 12J

- Added candidate-private skill-gap analysis using the selected context-aware BERT engine with preserved prototype limitations and evidence states.
- Added separate candidate confirmations, confirmed-learning-need roadmap generation, curated prerequisite ordering, graph cycle validation, and progress updates.
- Added Alembic revision `20261208_08`, stale analysis/roadmap tracking, privacy checks, and offline PostgreSQL integration tests.
- Preserved failed synthetic quality gates and did not claim production model qualification.

### Phase 12K

- Added role-scoped candidate, employer, and administrator dashboard aggregation from PostgreSQL.
- Added JSON/PDF/CSV reports, private controlled storage, checksums, provenance, stale state, and object-level authorization checks.
- Added CSV formula-cell neutralization, PDF page numbers/human-review notices, migration `20261208_09`, fictional samples, and Phase 12K verification tests.
- Preserved candidate privacy, active-application boundaries, operational-only administrator scope, and research-prototype limitations.

### Phase 12L

- Added the baseline backend audit, complete fictional PostgreSQL workflow integration test, and production configuration guardrails.
- Reverified all 71 model artifacts by SHA-256, reran all 13 offline runtime cases, and recorded serialized scikit-learn compatibility evidence.
- Added performance benchmarking, cache/concurrency measurements, OpenAPI export, endpoint inventory, security/deployment/frontend-readiness documentation, and final verification reports.
- Fixed a missing dashboard `Skill` import discovered by the new end-to-end test, added stale-report invalidation on source changes/withdrawals, and removed raw parser exception text from persisted resume error state.
- Confirmed local prototype completion without claiming production readiness; Phase 13 frontend implementation remains deferred.

### Phase 13A

- Added the separate `frontend/` Next.js App Router foundation with strict TypeScript, Tailwind, theme tokens, responsive role-oriented shells, and reusable accessible UI primitives.
- Added the contract-driven API client foundation, TanStack Query provider, backend health page, and explicit review/prototype result-state language without persisting tokens or inventing API data.
- Added frontend architecture/design-system documentation and local startup/verification instructions. Authentication, role authorization, feature workflows, and public deployment remain deferred to later phases.

### Phase 13A2

- Recovered local PostgreSQL configuration from the existing scoped application role without exposing credentials or modifying databases; health readiness and Alembic head verification now pass.
- Restored the full backend suite to 36 passing tests with zero skips, while preserving the known scikit-learn serialization warnings.
- Reduced frontend npm audit findings from 8 to 3 by applying the compatible ESLint 9 update and flat-config migration. Deferred Next 16/PostCSS and Zod 4 major migrations pending dedicated compatibility work.
- Added environment and dependency security verification reports.

### Phase 13H

- Added the dedicated Playwright 1.55.1 Chromium harness with isolated fictional PostgreSQL fixtures and dedicated server ports.
- Verified responsive public UI, candidate workflows, employer ranking/shared review, administrator operational routes, role boundaries, secure cookies, and protected report download in 6 passing browser tests.
- Added screenshot evidence and a visual PDF inspection artifact without retaining the temporary renderer dependency.
- Added frontend acceptance, testing, UI/UX, candidate portal, demo, browser, performance, feature-matrix, and final verification documentation.
- Recorded three unresolved npm audit findings requiring deferred Next 16/PostCSS and Zod 4 major migrations; no forced major upgrade was applied.
- Preserved human-review, prototype-only, unavailable-value, privacy, and non-production limitations.

### Phase 13B

- Added the professional public landing page with review-first product language, ten capability overview, candidate/employer calls to action, responsible-AI controls, FAQs, and responsive footer/theme controls.
- Added candidate/employer registration, login, session restoration, refresh rotation, logout/logout-all, supported profile updates, password change, and role-aware account settings.
- Added same-origin Next.js auth route handlers with HttpOnly SameSite cookies, request-protocol Secure handling, CSRF validation, fixed redirect destinations, backend error propagation, and server-side FastAPI role verification middleware.
- Verified the auth flow through live Next.js/FastAPI HTTP integration against the isolated PostgreSQL test database; no model or backend contract changes were made. Playwright remains unconfigured and is not claimed.

### Phase 13C

- Added the candidate portal navigation and responsive workflow pages for dashboard, resumes, skills, jobs, matching, recommendations, applications, review, skill gaps, roadmaps, reports, and settings.
- Added a strict same-origin candidate BFF allowlist with HttpOnly-cookie bearer forwarding, CSRF enforcement for mutations, protected binary downloads, and idempotent-read session refresh.
- Connected TanStack Query to actual PostgreSQL-backed dashboard, resume, extraction, skills, jobs, matching, recommendation, application, anomaly, skill-gap, roadmap, and report APIs with candidate-scoped invalidation.
- Added a synthetic candidate fixture and live HTTP verification for upload, duplicate detection, offline extraction, persisted skill extraction, deletion, session handling, and logout.
- Added `reports/candidate_portal_verification_v1.json`; no model artifacts or global packages were modified.

### Phase 13D

- Added the employer portal workflow pages and typed API layer for persisted dashboard metrics, employer-owned job CRUD, JD requirement extraction, applications, ranking, authorized resume review, neutral anomaly review, analytics, and reports.
- Added method/path restrictions to the same-origin BFF and application-scoped employer resume endpoints requiring active application sharing.
- Verified the fictional PostgreSQL employer workflow, cross-employer privacy rejection, offline ranking, report generation, frontend checks, backend regression suite, compilation, and pip check.
- Preserved human review, prototype-only ranking/scoring language, neutral inconsistency interpretation, candidate-private data boundaries, and no automatic hiring rejection. Phase 13E is recorded below.
### Phase 13E

- Added operational-only administrator APIs and pages for aggregate dashboard metrics, account management, live system/database/migration health, sanitized model monitoring, audit-log summaries, and operational reports.
- Added explicit BFF allowlist entries, typed administrator API clients, role-isolated navigation, status mutation safeguards, and minimal audit events.
- Verified fictional administrator workflows against PostgreSQL, including disable/reject/reactivate, self-disable protection, report generation/download/deletion, model metadata sanitization, and candidate/employer access rejection.
- Recorded actual 37-test backend regression, frontend checks, OpenAPI export, and remaining warnings/limitations in `reports/administrator_portal_verification_v1.json`.
### Phase 13F

- Added shared AI visualization components for entity offsets, skill evidence, null-aware score breakdowns, recommendation evidence, employment timelines, skill-gap confirmations, roadmap progress, searchable ranking states, stale/review notices, provenance, and sanitized model transparency.
- Integrated visualizations into candidate, employer, and administrator portal workflows without changing model artifacts, scoring formulas, authorization, or BFF behavior.
- Added sanitized component-level model evidence derived from the recorded runtime report; no model is loaded for page rendering and real-world performance remains unverified.
- Verified the real PostgreSQL/offline AI integration set, frontend typecheck/lint/build, backend compilation, and administrator transparency privacy assertions. Phase 13G is recorded below.

### Phase 13G

- Extended candidate, employer, and administrator dashboards with persisted status/category distributions, job/application/ranking summaries, report activity, audit summaries, deterministic UTC filters, and explicit empty/unavailable data handling.
- Added reusable Recharts analytics with accessible table alternatives and a shared report manager for supported report/source/format selection, stale state, protected downloads, and confirmed deletion.
- Improved JSON/PDF/CSV report documents with branding, timestamp/provenance metadata, executive summary language, structured wrapped PDF tables, repeating headers, page numbers, Unicode-safe font selection, and preserved CSV formula neutralization.
- Added fictional candidate, employer, and administrator report samples plus Phase 13G unit/integration coverage. No models, checkpoints, global packages, scoring formulas, or authorization boundaries were changed.
- Verified the full backend suite, frontend typecheck/lint/build, health checks, compilation, pip check, OpenAPI export, report authorization, and report format generation. Browser automation and visual PDF screenshot inspection remain unclaimed because compatible renderers/tooling are not installed.

### Phase 13I-A

- Reviewed and pinned the official Taste Skill, Impeccable, Emil Kowalski skills, and Microsoft Playwright repositories, including licenses, installation scripts, runtime requirements, launcher downloads, and hook behavior.
- Installed seven selected design skill payloads project-locally under `.codex/skills` without enabling hooks, telemetry, external AI providers, engine downloads, or additional permissions.
- Preserved the existing Playwright 1.55.1 package, Chromium harness, isolated ports, test database, frontend configuration, backend APIs, authentication, database schema, and model artifacts.
- Added `DESIGN_SKILLS_GUIDE.md` and `reports/design_skills_integration_v1.json`. Phase 13I-A does not include a website redesign; a new Codex session is required to refresh dynamic skill discovery.

### Phase 13I-B

- Completed an audit-only UI/UX review using the seven project-scoped design skill payloads, source inspection, and the existing isolated Playwright harness.
- Rebuilt the ignored frontend production bundle required by the browser harness and verified 6 passed, 0 failed, 0 skipped with fictional Phase 13H fixtures. Captured ten representative public, candidate, employer, and administrator screenshots under `samples/screenshots/phase13i_b/` with SHA-256 metadata.
- Added `UI_UX_DESIGN_AUDIT_V2.md`, `DESIGN_REFINEMENT_PLAN.md`, and `reports/design_audit_v2.json` with prioritized integrity, privacy, accessibility, evidence, responsive, typography, and motion findings.
- Preserved all application behavior, APIs, authentication, database state, models, dependencies, and Playwright configuration. No hooks, optional launchers, telemetry, or extra dependencies were enabled.

### Phase 13I-C

- Added the professional evidence-led design system V2 with semantic tokens, light/dark status colors, chart colors, focus treatment, reduced-motion support, and explicit component transitions.
- Remediated the six priority UI/accessibility findings from Phase 13I-B: ranking position zero, filesystem path exposure, persistent form labels, focus management, raw recommendation JSON, and destructive-action names.
- Added safe frontend BFF provenance filtering, structured recommendation evidence, null-aware ranking states, offset-aware entity evidence, and neutral review-first result language without changing backend contracts or AI behavior.
- Added `DESIGN_SYSTEM_V2.md`, `ACCESSIBILITY_REMEDIATION_REPORT.md`, `reports/design_system_verification_v2.json`, `reports/accessibility_remediation_v1.json`, and the ten-image `samples/screenshots/phase13i_c/manifest.json` evidence set.
- Verified frontend typecheck, lint, build, six Playwright tests, the 40-test backend suite, compilation, pip check, JSON validation, secret scan, and diff check. Existing scikit-learn serialization warnings and formal accessibility/browser coverage limits remain documented.

### Phase 13I-D

- Replaced the public landing page with a premium evidence-led recruitment SaaS experience using the existing V2 tokens and shared theme system.
- Added responsive public navigation, fictional product evidence preview, ten core capability rows, workflow steps, candidate/employer journeys, responsible-AI principles, FAQ, role-specific CTAs, and footer navigation.
- Added `frontend/src/components/landing/landing-nav.tsx`, the focused landing Playwright test, `LANDING_PAGE_REDESIGN_V2.md`, `reports/landing_page_redesign_v2.json`, and `samples/screenshots/phase13i_d/manifest.json`.
- Preserved all backend APIs, protected portals, authentication, authorization, database state, models, dependencies, and AI limitations. No fabricated metrics, social proof, hiring probabilities, or real personal data were added.
- Verified typecheck, ESLint, production build, all seven browser tests, responsive widths, light/dark themes, keyboard menu behavior, reduced motion, screenshot hashes, JSON validation, secret scan, and diff checks. Formal accessibility and cross-browser/device verification remain pending.

### Phase 13I-E

- Refined the candidate portal with grouped navigation, breadcrumbs, current-route context, contextual next actions, responsive hierarchy, and preserved mobile focus behavior.
- Improved candidate resume upload and management states, including accessible file labeling, drag feedback, live status messaging, privacy guidance, responsive tables, and accurate byte-size display.
- Replaced extraction-first JSON presentation with readable structured fields plus escaped technical disclosure; consolidated skill, matching, recommendation, inconsistency, skill-gap, roadmap, and report evidence surfaces.
- Preserved all backend/API contracts, model artifacts, scoring/recommendation algorithms, authorization boundaries, human-review rules, null/stale semantics, `qualified: false`, and candidate-reported roadmap progress.
- Added `CANDIDATE_PORTAL_REDESIGN_V2.md`, `reports/candidate_portal_redesign_v2.json`, `reports/candidate_portal_ui_verification_v2.json`, `frontend/src/components/candidate/candidate-page-intro.tsx`, `frontend/tests/phase13i_e_candidate.spec.ts`, and SHA-256 screenshot evidence under `samples/screenshots/phase13i_e/`.
- Verified frontend typecheck, ESLint, 36-route build, full 8-test Playwright suite, 40-test backend suite, compilation, pip check, JSON validation, and screenshot integrity. Six existing scikit-learn serialization warnings remain; formal WCAG, cross-browser/device, and production readiness remain unclaimed.

### Phase 13I-F

- Added grouped employer and administrator navigation with responsive role-specific sections, breadcrumbs, contextual next actions, and visible operational/privacy scope guardrails.
- Added persistent labels and descriptive accessible account actions for employer/admin controls while preserving existing job lifecycle, ranking, report, audit, model-monitoring, authorization, and withdrawal semantics.
- Added `EMPLOYER_PORTAL_REDESIGN_V2.md`, `ADMINISTRATOR_PORTAL_REDESIGN_V2.md`, `reports/employer_portal_redesign_v2.json`, `reports/administrator_portal_redesign_v2.json`, `frontend/src/components/portal/portal-context.tsx`, `frontend/tests/phase13i_f_portals.spec.ts`, and four fictional screenshot checksums under `samples/screenshots/phase13i_f/`.
- Targeted employer/admin Playwright verification passed 2/2 after rebuilding the Next.js production bundle. No backend, database, model, dependency, authentication, or candidate-portal changes were made.

### Phase 13I-G

- Added shared motion tokens and reduced-motion handling for buttons, navigation drawers, dialogs, tabs, toasts, upload dropzones, progress bars, score gauges, and chart entry transitions.
- Refined only targeted interaction feedback with explicit transform/opacity/color properties; no animation library, artificial delay, fake progress, backend change, database change, model change, or algorithm change was introduced.
- Added `MOTION_DESIGN_GUIDE.md`, `reports/motion_design_verification_v1.json`, `frontend/tests/phase13i_g_motion.spec.ts`, and the fictional screenshot manifest under `samples/screenshots/phase13i_g/`.
- Verified frontend typecheck, ESLint, 36-route production build, and the complete 12-test Playwright suite. Backend tests were not rerun because backend files were unchanged; the prior isolated 40/40 baseline remains valid.

### Phase 13I-H

- Completed final local UI/UX and functional acceptance across public authentication, candidate, employer, administrator, AI visualization, dashboard, report, theme, responsive, reduced-motion, and mobile-navigation surfaces.
- Added `frontend/tests/phase13i_h_acceptance.spec.ts`, 26 fictional-data screenshots with SHA-256 manifest, `FINAL_UI_UX_ACCEPTANCE_REPORT.md`, `UI_UX_COMPLETION_REPORT.md`, `reports/ui_ux_final_verification_v1.json`, and `reports/core_feature_acceptance_matrix_v2.json`.
- Final verification passed 14/14 Playwright tests, 40/40 backend tests, the 36-route production build, compilation, pip check, health endpoints, JSON validation, secret scan, and diff checks.
- Preserved human-review, prototype-only, null/stale, ranking-abstention, candidate-private and administrator privacy semantics. No backend contract, database schema, model, scoring algorithm, or new feature was changed.
- Recorded remaining scikit-learn warnings, npm audit findings, formal accessibility/cross-browser/device limits, and production infrastructure recommendations. Phase 14 was not started.

### Phase 14A

- Completed a read-only deep technical audit of the existing CV screening, matching, scoring, retrieval, ranking, extraction, skill-gap, chronology inconsistency, and experimental autoencoder implementations.
- Documented implemented, partial, unimplemented, and intentionally deferred capabilities, including experience/qualification limitations, ranking/calibration limitations, semantic contradiction gaps, cross-section consistency gaps, duplicate/keyword-stuffing gaps, and document-integrity gaps.
- Created `ADVANCED_CV_SCREENING_AUDIT.md`, `ADVANCED_FAKE_CV_DETECTION_AUDIT.md`, `CORE_AI_RESEARCH_ROADMAP_V2.md`, and `reports/core_ai_capability_audit_v1.json`.
- Recorded the absence of locally verifiable training-dataset provenance, annotation guidance, complete license/consent records, leakage-safe split manifests, and exact training reference outputs as research blockers rather than assumptions.
- Preserved human-review requirements, no automatic rejection, neutral inconsistency language, prototype-only status, and immutable model artifacts. No training, dependency change, model change, backend/frontend change, or next phase was started.

### Phase 14D

- Added an isolated research-only Advanced Screening Engine V2 under `evaluation/phase14d/` with contracts, structured feature extraction, local lexical retrieval, optional offline-only semantic adapter, null-aware fusion, grouped ranking, calibration helper, isolated training helpers, and evidence/provenance explanations.
- Added benchmark preparation, leakage/near-duplicate diagnostics, experiment, robustness, ablation, architecture-compliance and end-to-end verification scripts. The Phase 14C-4 synthetic benchmark remains evaluation-ineligible and no existing model registry or application code was changed.
- Recorded actual synthetic development comparisons, hard-negative quality limitations, semantic-model and LambdaMART blockers, and human-review/automatic-rejection safeguards in the Phase 14D documentation and reports.

### Phase 14D-2

- Added bounded local offline comparisons for frozen/fine-tuned SBERT, original/contextual BERT matching, TF-IDF, FAISS retrieval, and the existing neural ranking probe. Original checkpoints were loaded read-only and not modified.
- Added dataset remediation outputs: supported hard-negative metadata recovery, cross-split near-duplicate quarantine, clean candidate-split research copy, and immutable source manifests.
- Added structured screening adapters for explicit employment intervals, qualification null semantics and O*NET occupational context, plus hybrid logistic/random-forest/gradient-boosting experiments, calibration diagnostics and fictional counterfactual checks.
- Added `ADVANCED_SCREENING_COMPLETION_V2.md`, `SEMANTIC_MODEL_COMPARISON_V2.md`, `SCREENING_HARD_NEGATIVE_REMEDIATION_V1.md`, Phase 14D-2 scripts/tests and verification reports. No application integration, registry modification, automatic rejection, or Phase 14E work was performed.

### Phase 14F-1

- Reconstructed a separate 5,760-record, 16-category synthetic CV-integrity benchmark with split-by-template-family leakage controls, validated claim offsets, SHA-256 manifests and a dedicated claim-pair NLI representation. The original corpus was preserved.
- Acquired and pinned the approved lightweight `cross-encoder/nli-MiniLM2-L6-H768` checkpoint in `evaluation/phase14f1/models/` using a bounded allowlist. Verified its local files, hashes, actual config label mapping, CPU loading and offline inference without changing `MODEL_REGISTRY.json`.
- Added the local-only NLI adapter, research semantic engine extension, benchmark preparation/evaluation scripts, recall diagnostics, Colab fallback notebook and focused tests. No backend/frontend/API/database integration was performed.
- Recorded actual synthetic NLI metrics, baseline results, resource measurements and the prior low-recall failure-stage diagnosis. All semantic findings remain potential inconsistencies requiring human review; fraud verdicts remain null.

### Phase 14F-3

- Added an isolated screening optimization workspace with train-only hard-negative augmentation, a four-family synthetic final challenge, leakage checks, cached local SBERT embeddings and inference-only feature matrices.
- Executed full-clean TF-IDF/SBERT evaluation, bounded offline BERT cross-encoder inference, FAISS retrieval comparisons, hybrid pointwise/ranking experiments, calibration, hard-negative, ablation, counterfactual and fictional end-to-end diagnostics.
- Added `ADVANCED_SCREENING_OPTIMIZATION_V3.md`, `SCREENING_SEMANTIC_TRAINING_V3.md`, `ADVANCED_LEARNING_TO_RANK_V2.md`, `SCREENING_MODEL_SELECTION_V3.md`, three unexecuted Colab templates, isolated scripts/tests and the nine required JSON reports.
- Preserved synthetic/evaluation-ineligible status, evidence review, no automatic rejection and no hiring-probability interpretation. No application code, database, dependency, original checkpoint or `MODEL_REGISTRY.json` entry changed.

### Phase 14F-4

- Added isolated final core-AI research verification under `evaluation/phase14f4/`, including claim-pair retrieval comparison, frozen complete-CV integrity challenge evaluation, validation-only screening model selection, model manifest generation and architecture guards.
- Selected hybrid claim retrieval for research validation, TF-IDF primary screening retrieval with SBERT/FAISS fallback, Histogram Gradient Boosting fusion and Random Forest ranking. No selection is production-qualified or integrated into the application.
- Recorded the synthetic retrieval generalization failure, strict-versus-review integrity metrics, CPU/RSS measurements, inference-time feature contract and checkpoint hashes without modifying original artifacts or `MODEL_REGISTRY.json`.
- Added `FINAL_CORE_AI_ARCHITECTURE_V3.md`, `FINAL_SCREENING_MODEL_SELECTION_V4.md`, `FINAL_INTEGRITY_MODEL_SELECTION_V4.md`, `CORE_AI_RESEARCH_LIMITATIONS_V1.md`, `INDEPENDENT_EVALUATION_HANDOFF_V1.md`, handoff templates and focused Phase 14F-4 tests.
- Preserved human review, no automatic rejection, no fraud verdicts, no hiring-probability claims, synthetic benchmark limitations and the explicit boundary that Phase 14G was not started.

### Phase 16B - Secure Supabase Authentication Integration

- Audited and preserved the existing local Argon2id/JWT/rotating-refresh authentication and same-origin BFF flow.
- Added opt-in, fail-closed Supabase JWT verification using project JWKS for asymmetric signing keys and the documented Auth-server validation path for legacy HS256 projects.
- Added explicit `supabase_identity_links` mapping by provider subject to existing application UUID, with verified-ownership, approval-reference, duplicate and role-escalation safeguards.
- Added reversible Alembic revision `20261211_10`, focused security tests, Phase 16B architecture/migration/rollback reports and a sanitized machine-readable report.
- No cloud Auth users, existing accounts, password hashes, frontend routes, OAuth providers, SMTP, model artifacts or production settings were changed. Live Supabase Auth acceptance remains blocked pending approved isolated test accounts and cutover approval.

### Phase 14G

- Added the isolated `evaluation/phase14g/` independent-evaluation preparation workspace with frozen model manifests, provenance/consent/anonymization templates, screening/ranking/integrity schemas, leakage and offset validation, agreement calculation, adjudication preparation and evaluation-gate scripts.
- Added a self-contained local annotation workbench with hidden model predictions, browser-local save/resume and JSON/CSV export. It makes no network requests and does not modify the frontend application.
- Investigated O*NET, ESCO and Djinni/Lang-UK public-source candidates without downloading resume-like data. O*NET remains reference-only; project approval, privacy/consent, license/terms and retention evidence remain required for recruitment text.
- Added `INDEPENDENT_EVALUATION_PROTOCOL_V1.md`, `HUMAN_ANNOTATION_GUIDE_V2.md`, `INDEPENDENT_BENCHMARK_STATUS_V1.md`, `CORE_AI_INDEPENDENT_EVALUATION_V1.md`, and explicit blocked/pending reports with null independent metrics.
- Verified 6 focused Phase 14G tests, the full 40-test repository suite, compilation, pip check, manifest/checkpoint presence and protected-scope preservation. No model, API, database, frontend, `MODEL_REGISTRY.json` or original checkpoint was changed.
### Phase 16A-3 continuation — Supabase session-pooler automation

- Defaulted the secret-safe cloud setup wrapper to the supplied IPv4 shared session pooler and project-scoped administrator username; removed unnecessary host/user prompts from the normal path.
- Added fail-closed Supabase CA validation and rejected incomplete certificate downloads. No certificate was accepted from the unauthenticated URL that returned the official Supabase 404 page.
- Expanded cloud verification to include schema table/column equivalence, foreign-key/index/RLS/grant checks, least-privilege runtime flags, rollback-only CRUD and FastAPI startup checks.
- Cloud provisioning and runtime verification remain pending until the complete Dashboard CA certificate is available locally and the administrator enters the password through the hidden terminal prompt. No cloud mutation occurred in this continuation.
- Replaced the terminal-only password path with a masked paste-capable Windows dialog plus hidden terminal fallback; preflight now occurs before password input and failure categories are reported without secrets.
- Recorded the actual latest cloud attempt as an authentication failure after successful network preflight; raw driver details and credentials are excluded from reports.
- Added `setup_supabase.ps1` as the supported Windows workflow; it performs preflight, uses SecureString input, and guarantees temporary-secret cleanup.
- Fixed the PowerShell DNS preflight for strict-mode `Resolve-DnsName` CNAME/A responses; the launcher now safely validates IPv4 records before prompting for credentials.
- Replaced the unbounded `Test-NetConnection` preflight with a bounded IPv4 TCP probe so blocked pooler connections fail clearly without hanging the setup workflow.
- Updated the cloud setup failure message to report only the sanitized failure category instead of the previous generic cancellation text.

### Phase 16B-2 — Supabase authentication cloud verification preparation

- Added a server-only provider-aware Next.js BFF path for Supabase password sign-in, refresh-token rotation, current-user resolution, protected-route refresh and current-session sign-out.
- Preserved same-origin requests, HttpOnly access/refresh cookies, CSRF checks, database-controlled roles and fail-closed identity mapping; no silent local-auth fallback was introduced.
- Hardened local migration `20261211_10` with deny-by-default Data API grants, RLS and the restricted `cv_analyzer_app` backend policy; added an unapplied cloud migration preview and rollback SQL.
- Read-only Supabase preflight confirmed `ACTIVE_HEALTHY`, PostgreSQL 17.12, Alembic `20261208_09`, no security advisor lints, all 22 existing tables RLS-enabled, no public Data API grants and a restricted runtime role. The reviewed identity mapping migration was subsequently applied and verified as `20261211_10`.
- Frontend typecheck, lint and `git diff --check` passed. Auth-user creation, live sign-in/refresh/logout and production cutover remain blocked by the unavailable official Auth Admin capability; no unsafe direct SQL Auth creation or security relaxation was used.

### Phase 16B-2 — approved cloud mapping migration verification

- Applied the reviewed additive `20261211_10` identity-link migration to Supabase as migration `20261211094208`.
- Verified the identity table’s PK, user FK, provider-subject/application-user uniqueness, application-user index, RLS, backend-only policy, Alembic baseline and deny-by-default public grants.
- Re-ran focused backend authentication tests (`9 passed`), frontend typecheck and `git diff --check`.
- Live Auth fixtures were not created: the connected tools do not expose Auth Admin create/delete operations and no server-side Auth Admin key is available in the ignored local environment. The runtime-role rollback CRUD check is pending because the connected integration cannot impersonate `cv_analyzer_app`. No credentials, test identities, personal data or security relaxations were used.

### Phase 16B-3 — secure Auth acceptance runner prepared

- Added `setup_supabase_auth_phase16b3.ps1` and `scripts/phase16b3_auth_acceptance.py`.
- The workflow supports current server-side `sb_secret_...` keys and legacy `service_role` keys, validates them against the existing project, uses the existing `cv_analyzer_app` runtime connection with verify-full TLS, and never passes the Auth Admin credential to frontend processes.
- Generated passwords, access tokens and refresh tokens remain in memory; fictional Auth users and application fixtures are revoked/deleted in cleanup logic. No direct SQL writes to `auth.users` are used.
- Local syntax, compilation, focused authentication tests (`8 passed`) and `git diff --check` passed. The runner explicitly checks runtime unique/FK constraints, starts an isolated local backend and Next.js BFF with only the publishable key, verifies protected candidate and administrator routes plus disabled/unmapped rejection, and requires complete session/fixture cleanup before acceptance. The credential workflow is now a dedicated ignored `.env.cloud.auth-admin` file; it supports `sb_secret_...` and legacy `service_role` formats, validates without printing, and removes the file only after successful acceptance and cleanup.
- The latest Phase 16B-3 live attempt validated the Auth Admin credential, direct runtime CRUD and five fictional Auth-user creations, then stopped at JWT verification with an older unspecific `invalid_token` diagnostic. The runner now uses the publishable key for legacy-HS verification and records only the failing operation and exception type; no token or credential value is recorded. The process-scoped credential and all fictional fixtures were cleaned up.
- Corrected the latest file-based run's `bff_configuration` blocker: publishable/legacy anon keys remain preferred, while the validated Auth Admin key may serve only as a server-side local-BFF fallback when no client key is configured. The fallback is never exposed through `NEXT_PUBLIC_*`, browser code, screenshots or reports. Focused authentication tests, Python compilation, PowerShell parsing and `git diff --check` passed.

### Phase 16C continuation — Supabase/Gmail proposal and browser harness repair

- Repaired Playwright test-server port isolation by freezing a per-run offset across config, global setup and workers; full browser regression passed 24 tests with 3 existing explicit experimental skips.
- Added server-side Supabase email confirmation/recovery scaffolding with TokenHash exchange, safe redirect validation, recovery password update and non-enumerating resend/recovery responses.
- Added ignored `.env.supabase.smtp` preparation, a non-secret example, professional confirmation/recovery templates and the un-applied Gmail SMTP/Auth URL proposal.
- Verified Gmail STARTTLS and App Password requirements against official Google documentation and Supabase custom SMTP/email-template/redirect documentation. No cloud settings, credentials, mailbox, real account or production cutover was changed.

### Phase 16C-3 — Supabase default SMTP integration

- Switched the proposed academic-demo provider from Gmail custom SMTP to Supabase's built-in default SMTP service.
- Removed Gmail credentials, Google 2-Step Verification, App Password and domain-purchase requirements from the current acceptance procedure; retained custom SMTP configuration as an optional future path.
- Added the exact default-SMTP settings, stable redirect allowlist, project-team recipient restriction, current documented two-emails-per-hour limit and one-mailbox acceptance procedure.
- Recorded that hosted Auth settings and authorized recipients could not be locally verified without an authorized project key/dashboard session. No cloud mutation or email delivery attempt was made.

### Phase 16C-3 — approved restricted email acceptance preflight

- Recorded the approved default-SMTP target configuration and captured a non-secret rollback baseline.
- Verified the active free-tier project and found zero matching application accounts or identity links for the approved mailbox through read-only cloud SQL.
- Added the exact Dashboard handoff because the connected Supabase tools do not expose hosted Auth configuration, organization-member enumeration or Auth Admin account operations.
- No Auth settings, templates, redirects, users, sessions or emails were changed; restricted acceptance remains pending authorized mailbox confirmation and actual delivery.

### Phase 16C-3 — live acceptance continuation preflight

- Rechecked the approved mailbox against hosted Auth and application identity data; no matching account or link exists.
- Verified the restricted cloud runtime role with rollback-only DML, RLS, foreign-key and unique-constraint checks; all passed and rollback was clean.
- Stopped before sending the confirmation email because official Auth Admin create/delete authority is unavailable. No test identity or email was created, and the two-email limit was preserved.

### Phase 16C-3 — live recovery continuation and hydration fix

- Fixed the `ThemeToggle` server/client mismatch by using deterministic initial markup and mounted `next-themes` resolution.
- Added focused browser coverage for hydration errors on `/login`, `/forgot-password`, `/verify-email` and `/reset-password`.
- Typecheck, ESLint, production build and focused authentication browser regression passed; the existing Supabase recovery session and email-count budget were preserved.

### Phase 16C-3 - recovery-link renewal guard

- Added a guarded `renew-recovery` operation that preserves the existing fictional account and mapping, checks the local one-hour default SMTP window, and sends at most one replacement recovery email when eligible.
- No resend was attempted while the current window remained closed.

### Phase 16C-3 - implicit recovery-fragment runtime fix

- Rebuilt the generated Next.js cache after the missing `./5611.js` runtime error.
- Added secure handling for Supabase implicit recovery URL fragments through the same-origin CSRF-protected BFF session exchange.

### Phase 16C-3 - recovery-session diagnostics and persistent local verification servers

- Classified bearer-token 403 responses as expired/invalid recovery sessions instead of generic Supabase outages.
- Added a bounded persistent local verification-server operation for the existing mailbox recovery test.
- Verified the local BFF returns a precise 401 session-expiry response for an invalid recovery probe; no new email was sent.
## 2026-12-11 — Phase 16C-3 examination readiness

- Stopped SMTP retries after the default email rate limit was reached.
- Verified direct fictional-user password update through Supabase Auth Admin, new login, old-password rejection, refresh rotation, and session revocation.
- Removed temporary Auth/application fixtures and privileged local credential.
- Marked live email recovery acceptance pending SMTP delivery verification.
## 2026-12-12 — Local authentication freeze

- Restored local-demo startup flags for local JWT authentication and local PostgreSQL.
- Disabled cloud/OAuth/email-auth paths in the active local launcher while preserving their implementation files.
- Added local restoration and feature-readiness reports.

## 2026-12-17 — Phase 17C-0 production migration preparation

- Completed read-only discovery of the original Supabase production project `webmgxidfqqiviconzhg`.
- Reconfirmed the non-empty production inventory, PostgreSQL 17.12 target, Alembic `20261211_10`, explicit identity mappings, backend-only RLS/grants, and absence of Supabase Storage objects.
- Recorded the exact additive `email_auth_tokens` difference against the validated `20261211_11` schema without applying it.
- Reviewed the existing Supabase Auth BFF, JWKS verification, role authorization, HttpOnly/CSRF session handling, local rollback authentication, and local filesystem storage boundaries.
- Production migration remains NO-GO pending a fresh production backup, hosted Auth/SMTP configuration snapshot, local catalog credential verification, identity/storage plan, and explicit approval at the production mutation checkpoint. No production mutation was performed.

## 2026-12-17 — Phase 17C-1 backup and migration readiness

- Reconciled production Auth/application identity counts read-only and confirmed explicit identity mappings have no duplicate or broken application links.
- Added a fail-closed host-side backup and isolated PostgreSQL 17 restore runner; it requires verified TLS, protected ignored credentials, and a loopback-only disposable restore target.
- The managed environment rejected execution because protected production-data backup requires elevated host access. No backup or production mutation was claimed or performed; production remains NO-GO.

## 2026-12-17 - Phase 17C-1 host execution review and Phase 17C-2 preparation

- The authorized host reported successful fresh backup, isolated PostgreSQL 17 restore verification, and disposable PostgreSQL 17 rehearsal completion. The protected evidence files remain unreadable to the managed agent, so hashes, restore inventories, cleanup flags, and PostgreSQL 19-to-17 compatibility are not claimed as independently verified.
- Added a sanitized evidence extractor that prints only statuses, counts, archive sizes, SHA-256 values, and cleanup booleans; it never prints credentials, tokens, rows, or native command output.
- Prepared the Phase 17C-2 production runbook and machine-readable approval gates for the additive `20261211_10` -> `20261211_11` `email_auth_tokens` migration. No production schema, data, Auth, Storage, role, grant, RLS, SMTP, or configuration mutation was performed.
- Preserved the identity discrepancy gate, local-auth rollback dependency decision, private local storage boundary, and production NO-GO status.

## 2026-12-17 - Phase 17C final readiness

- Added read-only local user classification and aggregate Auth/provider-subject reconciliation tooling with no email-only linking and no credential/token output.
- Added the protected local PostgreSQL 19 archive to disposable PostgreSQL 17 compatibility mode and recorded parser/self-test results without claiming a blocked host restore as passed.
- Added the consolidated production readiness report, proposed additive `email_auth_tokens` operation, data/identity strategy, rollback boundaries, and final NO-GO checkpoint.

## 2026-12-17 - Phase 17D blocker resolution

- Repaired the Phase 17D production conflict scanner to reuse the verified
  Phase 17C connection, TLS, project-target, and local password-loading path.
- Added focused regression coverage and read-only storage recovery/key-rotation
  preflights without exposing credentials or private file paths.
- Confirmed 253 resume references remain unrecoverable in the approved local
  roots; no file or production mutation was performed.
- Kept the isolated merge rehearsal and production execution blocked pending
  authorized host conflict scanning, key rotation, storage decisions, and
  final approval.
