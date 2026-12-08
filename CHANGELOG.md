# Changelog

## Unreleased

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

### Phase 13B

- Added the professional public landing page with review-first product language, ten capability overview, candidate/employer calls to action, responsible-AI controls, FAQs, and responsive footer/theme controls.
- Added candidate/employer registration, login, session restoration, refresh rotation, logout/logout-all, supported profile updates, password change, and role-aware account settings.
- Added same-origin Next.js auth route handlers with HttpOnly SameSite cookies, request-protocol Secure handling, CSRF validation, fixed redirect destinations, backend error propagation, and server-side FastAPI role verification middleware.
- Verified the auth flow through live Next.js/FastAPI HTTP integration against the isolated PostgreSQL test database; no model or backend contract changes were made. Playwright remains unconfigured and is not claimed.
