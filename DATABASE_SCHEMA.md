# Database Schema — Phase 12C

The persistence design uses PostgreSQL with UUID primary keys, UTC-aware timestamps, foreign keys, explicit status/review fields, and JSONB-compatible flexible output columns. Resume binaries and model checkpoints are never stored in PostgreSQL; `resumes.storage_uri` and report storage references point to controlled external storage.

Phase 12D adds `refresh_sessions`, which stores only SHA-256 hashes of refresh tokens and supports rotation, replay detection, expiration, revocation, and logout-all operations.

Phase 12F revision `20261208_04` adds job location/employment type/content versions and standalone match provenance (`resume_id`, `job_id`, input versions) while keeping `application_id` nullable for analysis that is not an application. Taxonomy rows use artifact `skill_id` values as stable `skill_key` values.

## Tables

| Table | Purpose |
|---|---|
| `users` | Candidate, employer, and administrator identities and roles. |
| `candidate_profiles` | Candidate-owned profile metadata. |
| `employer_profiles` | Employer organization metadata. |
| `resumes` | Resume file metadata, checksum, storage reference, and extraction state. |
| `resume_extractions` | Versioned structured extraction output, extracted text, model provenance, timing, and review flag. |
| `skills` | Canonical taxonomy entries and taxonomy version. |
| `resume_skills` | Resume-to-skill association, evidence, and verification status. |
| `jobs` | Employer-owned job descriptions and extraction output. |
| `job_skills` | Job-to-skill requirement associations. |
| `applications` | Candidate/job relationship and human-review state. |
| `match_results` | Versioned match scores and model provenance. |
| `ranking_runs` | Versioned ranking execution for a job. |
| `ranking_results` | Candidate positions and outputs within a ranking run. |
| `anomaly_results` | Versioned inconsistency evidence and signals requiring review; includes optional authorized application, extraction/resume versions, reference date, and stale state; never proof of fraud. |
| `job_recommendations` | Versioned candidate-private published-job recommendation outputs requiring verification, with run, resume/job/catalog versions, rank, and stale state. |
| `skill_gap_results` | Versioned candidate-private skill-gap predictions, evidence, resume/job versions, and stale state requiring verification. |
| `skill_gap_confirmations` | Separate candidate self-reported decisions about predicted skill needs. |
| `learning_roadmaps` | Candidate-private confirmed-gap knowledge-graph roadmap outputs, progress, and stale state. |
| `reports` | Controlled report references and flexible report data. |
| `audit_logs` | Actor, action, resource, and non-sensitive audit details. |
| `refresh_sessions` | Hashed refresh-token sessions, expiry, rotation, and revocation state. |

## Design decisions

- UUIDs avoid exposing sequential identifiers across tenant boundaries.
- Foreign keys use `CASCADE` only for owned child records, `RESTRICT` for canonical skills, and `SET NULL` for optional historical references.
- Unique constraints prevent duplicate users, profile ownership, skill associations, and candidate/job applications.
- PostgreSQL uses JSONB for evolving model outputs, evidence, provenance, and reports; SQLAlchemy uses a portable JSON fallback for unit tests.
- Model output rows retain `model_version` and `artifact_provenance` for research traceability.
- Hiring-related outputs carry human-review or verification states and are not hiring probabilities or automatic rejection decisions.
- The schema contains no passwords in seed data; authentication is deferred to Phase 12D.
- Phase 12G revision `20261208_05` adds explicit application resume sharing, shared/withdrawn timestamps, ranking top-k configuration, application links on ranking results, and retrieval rank. Legacy application rows may retain a null resume association after migration; new API-created applications always require an owned selected resume.
- Phase 12H revision `20261208_06` adds anomaly application authorization, extraction/resume version metadata, explicit reference dates, and stale-analysis tracking. Downgrade/re-upgrade is tested only on `cv_analyzer_test`.
- Phase 12I revision `20261208_07` adds recommendation run IDs, resume provenance, rank, resume/job/catalog versions, and stale-state tracking. Recommendation rows never represent hiring probabilities.
- Phase 12J revision `20261208_08` adds skill-gap resume provenance, confirmation records, roadmap target jobs, progress/stale state, and version tracking. Confirmations and completion do not verify competence or modify ranking.
- Phase 12K revision `20261208_09` adds report format/status, source IDs and versions, authorization scope, content hash/size/type, and stale metadata. Downgrade/re-upgrade is tested only on `cv_analyzer_test`.
- Phase 12L did not add a migration; it verified the `20261208_09` head, report metadata persistence, source-version tracking, stale invalidation, and withdrawal authorization against the isolated test database.
