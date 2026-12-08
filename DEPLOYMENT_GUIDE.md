# Local deployment guide

1. Use the project `.venv` interpreter and install `requirements-dev.txt`; install `requirements-ml.txt` only after model artifacts are present.
2. Copy `.env.example` to `.env` and set `DATABASE_URL`, `TEST_DATABASE_URL`, `POSTGRES_APP_PASSWORD`, and a strong `JWT_SECRET_KEY`. Use the `cv_analyzer_app` role for runtime; administrator provisioning variables are never needed by the API.
3. Apply migrations with `\.venv\Scripts\python.exe -m alembic upgrade head`.
4. Confirm `GET /health` and `GET /health/database`.
5. Start locally with `\.venv\Scripts\python.exe -m uvicorn app.main:app --reload`.
6. Run tests with the isolated test database environment loaded.

Model artifacts must remain in the local `models/` tree and are verified against `reports/model_transfer_verification_20261208.json`. Do not download or retrain artifacts during startup. Private files are stored under `.data/resumes` and `.data/reports`; these directories are not public static mounts.

Docker Compose contains an optional PostgreSQL service definition but Docker execution was not verified in Phase 12L. Before deployment, add TLS/reverse-proxy controls, backups, retention, antivirus/parser isolation, task workers, and centralized rate limiting. Safe shutdown means stop accepting traffic, allow active requests/jobs to finish, then stop the worker process; do not delete database or artifact directories.
