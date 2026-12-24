# CV Analyzer AI

CV Analyzer AI is a full-stack academic prototype for resume analysis and
recruitment workflows. It contains a FastAPI backend, a Next.js frontend, a
PostgreSQL data layer, and opt-in experimental AI components.

The project supports three role-based experiences:

- **Candidates**: manage resumes and skills, discover jobs, review compatibility
  and recommendations, track applications, and request learning roadmaps.
- **Organizations**: manage jobs and applications, review active resume shares,
  inspect screening and integrity review signals, and generate reports.
- **Administrators**: manage account status and view operational health,
  sanitized model metadata, audit activity, and aggregate reports.

> [!IMPORTANT]
> This is a local academic prototype, not a hiring or production decision
> system. Matching, ranking, inconsistency, recommendation, and skill-gap
> outputs are review signals. They must not be presented as hiring
> probabilities or used for automatic acceptance or rejection.

## Technology stack

| Area | Technology |
| --- | --- |
| API | Python, FastAPI, Pydantic, SQLAlchemy, Alembic |
| Database | PostgreSQL |
| Frontend | Next.js App Router, React, TypeScript, Tailwind CSS |
| Authentication | Local JWT or opt-in Supabase Auth |
| UI state and data | TanStack Query, React Hook Form, Zod |
| AI/ML | Lazy CPU-compatible loaders for local Sentence Transformers, BERT, FAISS, ranking, and integrity components |
| Browser verification | Playwright, Chromium |

## Repository layout

```text
app/          FastAPI application, routes, services, persistence, and ML integration
frontend/     Next.js candidate, organization, and administrator portals
migrations/   Alembic database migrations
models/       Locally stored model artifacts
evaluation/   Approved datasets, manifests, development experiments, and benchmarks
tests/        Backend test suite
scripts/      Database, migration, verification, and controlled setup utilities
reports/      Generated verification evidence
samples/      Fictional report and screenshot fixtures
docs/         Additional generated or maintained documentation
```

## Prerequisites

- Windows PowerShell
- Python 3.13 in the project virtual environment
- PostgreSQL for local persistence
- Node.js and npm

Python 3.12 is also the preferred target for some future ML compatibility,
but the repository's verified local environment uses Python 3.13.2.

## Local setup

### 1. Configure Python and environment variables

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements-dev.txt
Copy-Item .env.example .env
```

Set `DATABASE_URL` to the isolated local PostgreSQL database. Set
`JWT_SECRET_KEY` to a strong development-only value. Keep
`DATABASE_TARGET=local`, `ALLOW_CLOUD_MIGRATIONS=false`, and
`EXPERIMENTAL_CORE_AI_ENABLED=false` unless a later approved workflow
explicitly requires them.

Never use PostgreSQL administrator credentials or secrets in application
runtime configuration. The application should use the scoped
`cv_analyzer_app` role.

### 2. Prepare the local database

Create an isolated PostgreSQL database and application role, then apply
migrations:

```powershell
.\.venv\Scripts\python.exe -m alembic upgrade head
```

Optionally add fictional local seed data:

```powershell
.\.venv\Scripts\python.exe -m scripts.seed_database
```

The seed and test configuration must remain separate from application or
cloud databases.

### 3. Start the API

```powershell
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

- API documentation: `http://127.0.0.1:8000/docs`
- Health: `http://127.0.0.1:8000/health`
- Database health: `http://127.0.0.1:8000/health/database`
- OpenAPI JSON: `http://127.0.0.1:8000/openapi.json`

### 4. Start the frontend

```powershell
cd frontend
Copy-Item .env.example .env.local
npm.cmd install
npm.cmd run dev
```

Open `http://127.0.0.1:3000`.

`frontend/.env.local` must contain only server/client URL configuration:

```dotenv
NEXT_PUBLIC_API_BASE_URL=http://127.0.0.1:8000
BACKEND_API_BASE_URL=http://127.0.0.1:8000
FRONTEND_ORIGIN=http://127.0.0.1:3000
```

Frontend API requests use a same-origin, allowlisted Next.js BFF. Browser code
does not receive bearer tokens, and cookie-authenticated mutations require
CSRF validation. FastAPI authorization remains authoritative.

## Creating an administrator

Administrator accounts are created through a controlled local command, not
public registration:

```powershell
.\.venv\Scripts\python.exe -m scripts.create_admin
```

The command must not be run against an environment whose identity and account
status have not been confirmed.

## Verification

### Backend

```powershell
.\.venv\Scripts\python.exe -m pytest
.\.venv\Scripts\python.exe -m compileall app tests scripts
```

The test suite may require a configured isolated PostgreSQL test database.
Never point `TEST_DATABASE_URL` at a remote or production database.

### Frontend

```powershell
cd frontend
npm.cmd run typecheck
npm.cmd run lint
npm.cmd run build
```

For the dedicated Playwright workflow, follow
[FRONTEND_TESTING_GUIDE.md](FRONTEND_TESTING_GUIDE.md). Browser runs should use
fictional fixtures, dedicated ports, and the isolated `cv_analyzer_test`
database.

## ML runtime

Install ML dependencies only after reviewing the approved artifact inventory:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-ml.txt
```

The runtime is designed to be CPU-compatible and lazy: FastAPI startup does
not load every model. Experimental features remain disabled by default.

Before relying on any model component, review:

- [MODEL_REGISTRY.json](MODEL_REGISTRY.json)
- [FINAL_AI_MODEL_INVENTORY.md](FINAL_AI_MODEL_INVENTORY.md)
- [PROJECT_LIMITATIONS_AND_FUTURE_WORK.md](PROJECT_LIMITATIONS_AND_FUTURE_WORK.md)
- [CORE_AI_RESEARCH_LIMITATIONS_V1.md](CORE_AI_RESEARCH_LIMITATIONS_V1.md)

Synthetic and smoke-test results are feasibility evidence only. They are not
independent benchmarks, real-world accuracy estimates, or hiring validation.

## Authorization and privacy boundaries

- Candidate resumes and private analysis belong to the candidate.
- Employer access requires employer-owned jobs and an explicit active
  application sharing relationship.
- Withdrawing an application revokes active resume and anomaly access.
- Candidate recommendations, skill gaps, and learning roadmaps are private.
- Administrator APIs and screens are operational-only and must not expose
  private candidate content or credentials.
- Public registration and profile updates cannot assign administrator roles.
- Resume binaries are stored outside PostgreSQL and must not be logged or
  exposed through storage paths.
- Report exports must preserve provenance, checksums, stale state, and
  human-review notices.

## Cloud database and authentication status

Cloud preparation and Supabase integration controls exist, but normal local
development must remain on `DATABASE_TARGET=local`. Cloud migrations are
approval-gated by `ALLOW_CLOUD_MIGRATIONS=true` and should not be initiated
from routine test commands.

Primary references:

- [CLOUD_DATABASE_CONNECTION_GUIDE_V1.md](CLOUD_DATABASE_CONNECTION_GUIDE_V1.md)
- [CLOUD_DATABASE_SECURITY_PLAN_V1.md](CLOUD_DATABASE_SECURITY_PLAN_V1.md)
- [SUPABASE_AUTH_ARCHITECTURE_V1.md](SUPABASE_AUTH_ARCHITECTURE_V1.md)
- [DEPLOYMENT_GUIDE.md](DEPLOYMENT_GUIDE.md)

Cloud URLs, service keys, certificates, backups, password hashes, and resume
contents must never be committed or placed in tracked handoff documentation.

## Core documentation

| Topic | Documentation |
| --- | --- |
| Project status | [PROJECT_STATUS.md](PROJECT_STATUS.md) |
| Change history | [CHANGELOG.md](CHANGELOG.md) |
| System architecture | [FINAL_SYSTEM_ARCHITECTURE.md](FINAL_SYSTEM_ARCHITECTURE.md) |
| API reference | [API_REFERENCE.md](API_REFERENCE.md) |
| OpenAPI contract | [docs/openapi.json](docs/openapi.json) |
| Database schema | [DATABASE_SCHEMA.md](DATABASE_SCHEMA.md) |
| Authentication | [AUTHENTICATION.md](AUTHENTICATION.md) |
| Candidate portal | [CANDIDATE_PORTAL.md](CANDIDATE_PORTAL.md) |
| Organization portal | [EMPLOYER_PORTAL.md](EMPLOYER_PORTAL.md) |
| Administrator portal | [ADMINISTRATOR_PORTAL.md](ADMINISTRATOR_PORTAL.md) |
| Frontend architecture | [FRONTEND_ARCHITECTURE.md](FRONTEND_ARCHITECTURE.md) |
| Frontend testing | [FRONTEND_TESTING_GUIDE.md](FRONTEND_TESTING_GUIDE.md) |
| AI visualization | [AI_VISUALIZATION_GUIDE.md](AI_VISUALIZATION_GUIDE.md) |
| Academic demonstration | [ACADEMIC_DEMONSTRATION_GUIDE.md](ACADEMIC_DEMONSTRATION_GUIDE.md) |

## Current evidence and limitations

The project has substantial local implementation and verification evidence,
including PostgreSQL integration, role-based portals, report workflows,
Playwright acceptance runs, and model smoke tests. The exact results and
limitations are recorded in [PROJECT_STATUS.md](PROJECT_STATUS.md),
[FINAL_PROJECT_ACCEPTANCE_REPORT.md](FINAL_PROJECT_ACCEPTANCE_REPORT.md), and
the JSON reports under [reports/](reports/).

This repository should not be described as production-ready or AI-validated
until independent evaluation, security review, cross-browser testing,
deployment verification, and qualified real-world model evaluation are
completed.
