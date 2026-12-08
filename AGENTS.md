# CV Analyzer Development Instructions

## Scope

This repository contains the local backend and frontend prototype for the CV Analyzer Bachelor of Information Technology project. Phases 12A through 12L and 13A through 13B are implemented or verified locally; Phase 13C and later frontend work remain deferred.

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
- Production mode must reject insecure JWT/database/CORS defaults. Keep the application role separate from PostgreSQL provisioning credentials and report only variable names when auditing local secrets.
- Maintain the exported OpenAPI contract and frontend-readiness documentation whenever endpoint contracts change. Do not start Phase 13C or later frontend work without explicit approval; Phase 13B must preserve the FastAPI contract and backend authorization boundaries.

## Workflow

- Inspect existing interfaces before integrating models.
- Use small, focused modules with clear boundaries between API, services, persistence, and ML inference.
- Update `PROJECT_STATUS.md`, `MODEL_REGISTRY.json`, and `CHANGELOG.md` after each approved phase.
- Run the test suite before reporting completion and report actual failures.
