# Backend architecture — Phase 12L

The backend is a synchronous FastAPI application whose synchronous route handlers execute in Starlette's worker threadpool. PostgreSQL is accessed through SQLAlchemy 2.x and Psycopg 3; Alembic owns additive schema changes. The current head is `20261208_09` and the ORM metadata contains 21 tables including Alembic metadata.

Layers:

- `app/api/routes/` — HTTP contracts, authentication dependencies, role checks, and object-level authorization.
- `app/schemas/` — Pydantic request/response validation.
- `app/services/` — document parsing, feature orchestration, scoring, ranking, recommendations, skill gaps, dashboards, and reports.
- `app/repositories/` — database access helpers for ownership-scoped queries.
- `app/ml/` — CPU device selection, verified artifact registry, lazy loading, thread locks, and bounded LRU cache.
- `app/storage/` — UUID-named private resume/report files outside PostgreSQL.
- `models/` — unchanged transferred research artifacts and inference modules.

Heavy inference is lazy and protected by process-local bounded semaphores. Dashboard/report generation uses persisted data and does not initialize ML models. Production deployments should use worker processes and a durable task queue for long-running extraction and model operations.
