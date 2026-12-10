# Academic Demonstration Guide

## Prerequisites

- Windows with PostgreSQL running.
- Python 3.13.2 in the project `.venv`.
- Node.js 22.14.0 and npm 10.9.2.
- Fictional data only; use the isolated `cv_analyzer_test` database for browser demonstrations.

## Start the backend

```powershell
cd C:\Users\chitr\cv-analyzer-ai
.\.venv\Scripts\Activate.ps1
.\.venv\Scripts\python.exe -m alembic current
uvicorn app.main:app --host 127.0.0.1 --port 18000
```

Check `http://127.0.0.1:18000/health` and `/health/database`. Keep application credentials in `.env`; do not display them.

## Start the frontend

```powershell
cd C:\Users\chitr\cv-analyzer-ai\frontend
npm.cmd run dev -- --hostname 127.0.0.1 --port 13000
```

Open `http://127.0.0.1:13000`. Use the fictional resume at `samples/phase13h-fictional-resume.txt`.

## Demonstration workflow

1. Register a fictional candidate and employer.
2. Employer creates and publishes a fictional job, then extracts requirements.
3. Candidate uploads and extracts the fictional resume, reviews evidence and skills, browses jobs, matches the resume, views candidate-private recommendations and runs skill-gap analysis.
4. Candidate confirms an optional learning need only as a fictional user action and views the roadmap/progress states.
5. Candidate submits an application with explicit resume sharing.
6. Employer reviews the authorized resume, ranking, neutral integrity observations, dashboards and reports.
7. Administrator views health, users, audit and sanitized model metadata only.

## Experimental 14H demonstration

The normal application keeps experimental features disabled. For the isolated Playwright harness only:

```powershell
cd C:\Users\chitr\cv-analyzer-ai\frontend
$env:PHASE14H2_EXPERIMENTAL = "1"
npx.cmd playwright test tests/phase14h2.spec.ts
```

This verifies explicit candidate screening/integrity opt-in, employer ranking, authorized employer integrity review and unauthenticated BFF rejection. Experimental results are review signals and are not hiring probabilities or fraud findings.

## Troubleshooting

- If database health is unavailable, start PostgreSQL and check the ignored local `.env` without printing it.
- If frontend requests fail, confirm `BACKEND_API_BASE_URL` and `FRONTEND_ORIGIN` in `frontend/.env.local`.
- If experimental routes return 404, the server-side experimental flags are disabled; this is the safe default.
- If a resume has no extractable PDF text, report OCR required; do not invent text.

## Academic limitations

Use the exact limitations in [PROJECT_LIMITATIONS_AND_FUTURE_WORK.md](PROJECT_LIMITATIONS_AND_FUTURE_WORK.md). Do not claim real-world accuracy, independent evaluation, fairness certification, production security or autonomous hiring.
