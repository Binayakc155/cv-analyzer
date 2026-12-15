# CV Analyzer Development Instructions

## Scope

This repository contains the local backend and frontend prototype for the CV Analyzer Bachelor of Information Technology project. Phases 12A through 12L and 13A through 13H are implemented or verified locally; later work remains deferred.

## Engineering rules

- Treat research models as prototypes and preserve their original files.
- Never fabricate predictions, metrics, artifact presence, or test results.
- Keep model loading lazy and CPU-compatible by default.
- Keep secrets, paths, and deployment configuration in environment variables.
- Hiring-related outputs require human review and must not automatically reject candidates.
- Inconsistency flags are signals for review, not proof of fraud.
- Skill-gap predictions require verification.
- Do not download large datasets or checkpoints without explicit approval.
- Keep PostgreSQL credentials in environment variables and never commit them.
- Do not claim database integration, migrations, or seed repeatability passed without a real isolated PostgreSQL database.
- Never use the PostgreSQL administrator credential in application runtime configuration; use the scoped application role.
- Never allow public registration or profile updates to assign administrator roles.
- Resume files are private candidate data: enforce ownership, keep binaries outside PostgreSQL, never log contents, and preserve human review for extraction outputs.
- Do not treat extraction confidence, inconsistency flags, skill gaps, rankings, or recommendations as verified hiring decisions.
- Preserve canonical skill IDs, evidence offsets, negative/aspirational claims, ambiguity, and model disagreement in Phase 12F outputs.
- Employer access to candidate resumes or matching is denied unless an explicit sharing/application relationship exists.
- Applications must explicitly identify the shared resume; withdrawn applications must not remain eligible for active rankings.
- Keep weighted match scores separate from neural ranking scores and synthetic calibration outputs.
- Treat resume inconsistency outputs as review observations only; never as proof of fraud, a probability, a rejection signal, or a ranking penalty.
- Require explicit active application sharing for employer access to private anomaly analysis and revoke access on withdrawal.
- Keep job recommendations candidate-private, based only on published local jobs, and separate from match scores and ranking scores.
- Preserve skill-gap prototype limitations: no fabricated gaps, no overall gap score, no ranking penalties, and no claim that candidate confirmations or roadmap completion verify competence.
- Dashboard analytics must aggregate actual persisted records with deterministic ordering and UTC filters; reports must recheck object authorization on every read/download and never expose storage paths or private candidate learning data to employers.
- Report exports must carry provenance, format, content hash, stale state, and human-review notices. CSV exports must neutralize spreadsheet formula cells and outputs must not imply hiring probabilities.
- Phase 12L completion evidence must come from the isolated PostgreSQL test database, offline local artifacts, and actual commands; never convert historical measurements or smoke tests into production guarantees.
- Candidate frontend data access must use the strict same-origin BFF allowlist. Never expose bearer tokens to browser code or add an unrestricted backend proxy. Preserve CSRF checks for all cookie-authenticated mutations.
- Candidate pages must render actual API data or explicit empty/unavailable states. Do not invent employer names, salaries, dates, confidence values, scores, job statistics, skill proficiency, or asynchronous progress.
- Production mode must reject insecure JWT/database/CORS defaults. Keep the application role separate from PostgreSQL provisioning credentials and report only variable names when auditing local secrets.
- Maintain the exported OpenAPI contract and frontend-readiness documentation whenever endpoint contracts change. Do not start later frontend phases without explicit approval; each phase must preserve the FastAPI contract and backend authorization boundaries.

## Employer portal controls

- Employer UI and APIs must use employer-owned jobs and active application sharing as the authorization boundary.
- Never expose candidate-private recommendations, skill gaps, learning roadmaps, or unrelated reports to an employer.
- Ranking and matching outputs are experimental and require human review; never present them as hiring probabilities or automatic rejection decisions.
- Inconsistency outputs are neutral review observations and never proof of fraud.
- Keep the same-origin BFF method/path allowlist explicit; do not add an unrestricted proxy.

## Administrator portal controls

- Administrator screens and APIs are operational-only: do not request, display, or export private candidate resume, recommendation, skill-gap, roadmap, or extraction content.
- User management may search, filter, paginate, disable, and reactivate accounts, but must never expose passwords, password hashes, tokens, or arbitrary role assignment.
- Preserve self-disable and last-active-administrator safeguards; every status mutation must create a minimal operational audit event.
- Model monitoring is read-only sanitized registry/runtime metadata. Never load every model at startup, upload/delete/retrain artifacts, or claim accuracy, fairness, qualification, or hiring validity from a smoke test.
- Keep skill-gap qualification explicitly false and preserve prototype, synthetic-benchmark, and human-review limitations.

## AI visualization controls

- Visualizations must be derived from authorized API payloads only; never invent confidence, proficiency, ranking positions, dates, prerequisites, prices, or missing values.
- Render resume text as escaped React text. Validate entity offsets and handle overlaps without injecting HTML.
- Keep null score components unavailable rather than converting them to zero. Match, ranking, recommendation, anomaly, skill-gap, and roadmap outputs are review signals, not hiring probabilities or fraud findings.
- Preserve stale, evidence-review, not-reranked, withdrawn, prototype-only, and `qualified: false` states visibly and accessibly.
- Administrator transparency must use sanitized registry/runtime/evaluation evidence and must not load models, expose filesystem paths, or combine metrics from different datasets.

## Phase 13H browser and UX controls

- Use only fictional browser fixtures and the isolated `cv_analyzer_test` database; never place credentials, tokens, or real resume data in screenshots or test artifacts.
- Keep the Playwright harness on dedicated ports and clean only its own `phase13h-` fixtures. Do not kill or modify unrelated development servers.
- Treat Chromium browser evidence as local integration evidence, not cross-browser, real-device, load, penetration, or production verification.
- Preserve responsive, keyboard/label, escaped-text, null/unavailable, stale, review-required, prototype-only, and role-authorization states in visual changes.
- Record actual test counts, warnings, audit findings, and limitations in the Phase 13H reports; never convert a passing UI test into a production-readiness claim.

## Workflow

- Inspect existing interfaces before integrating models.
- Use small, focused modules with clear boundaries between API, services, persistence, and ML inference.
- Update `PROJECT_STATUS.md`, `MODEL_REGISTRY.json`, and `CHANGELOG.md` after each approved phase.
- Run the test suite before reporting completion and report actual failures.

## Phase 14C-3 research authorization

- The current research scope is frozen to advanced CV screening and CV integrity/contradiction detection.
- Public dataset acquisition is permitted only when source URL, license, provenance, privacy review, hashes and intended use are recorded.
- O*NET reference data may support occupational context and feature preparation, but is not applicant evidence or an evaluation label set.
- Synthetic pilots are development fixtures only and must never be reported as human ground truth or real-world model performance.
- Preserve independent evaluation boundaries, candidate/job/document grouping, duplicate checks and annotator disagreement.
- Do not train or integrate models without an approved, licensed dataset and an independently annotated, frozen evaluation set.
- Anomalies and contradictions are neutral review signals; they never establish fraud, dishonesty or automatic rejection.

## Phase 14C-4 development-experiment controls

- Keep acquired public data and generated development data under isolated `evaluation/phase14c4/` paths with manifests, hashes, license/provenance and explicit human-label/evaluation-eligibility flags.
- Synthetic held-out measurements are feasibility evidence only; do not describe them as independent benchmarks, real-world accuracy or hiring/fraud probabilities.
- Split screening data by candidate and job groups and integrity data by document groups; retain near-duplicate findings for review rather than hiding them.
- Save experimental checkpoints only under versioned evaluation directories. Never overwrite or register them as application production candidates without a separately approved evaluation phase.
- Prefer bounded CPU experiments when GPU is unavailable. Record memory, duration, unavailable dependencies and failed runs honestly.

## Phase 16A cloud database preparation controls

- Keep `DATABASE_TARGET=local` until a later phase is explicitly approved; never activate a Supabase URL through an implicit fallback.
- Reject remote `TEST_DATABASE_URL` values and keep automated tests on the isolated local PostgreSQL test database.
- Cloud Alembic execution is approval-gated by `ALLOW_CLOUD_MIGRATIONS`; never run cloud migrations from an ordinary local test command.
- Use separate migration and runtime identities, least privilege, TLS with certificate verification where supported, and no administrator credential in application runtime.
- Do not place database URLs containing passwords, Supabase service keys, CA material, user records, password hashes, resume contents, backups, or model artifacts in tracked handoff files.
- Treat `evaluation/cloud_migration/schema_v1.sql` as a reviewed schema snapshot only; resolve the historical clean-database Alembic duplicate-column issue before cloud initialization.
- Keep local database backups under ignored storage, verify checksums and readability, and never restore destructively over the application or isolated test database.
- Do not enable permissive RLS policies to make the application work. Preserve candidate ownership, employer active-application sharing, withdrawal revocation, administrator privacy, and human-review boundaries.
