# Supabase Schema Compatibility V1

## Compared systems

| Item | Local evidence | Supabase target |
|---|---|---|
| PostgreSQL | 19.0 on Windows | 17.12, supplied project detail |
| Alembic | `20261208_09 (head)` | empty project; not reverified by Codex |
| Application tables | 21 | 0 before migration, supplied project detail |
| Extensions | `plpgsql` only | managed Supabase extensions; no extra extension required by this schema |
| Enums/sequences | no application enums; no application sequences | no requested dependency |

## Static compatibility findings

The live schema uses standard PostgreSQL features: UUID columns, `JSONB`, JSON,
`timestamp with time zone`, text/varchar/integer/float/boolean values, standard
foreign keys, indexes, unique constraints and `ON DELETE` actions. No local
filesystem ownership commands, tablespaces, custom extensions, procedural
functions, enum types or version-specific PostgreSQL 19 syntax are required by
the application schema snapshot.

The static conclusion is favorable for PostgreSQL 17.12, but it is not a target
execution proof. PostgreSQL 19 is newer than the target, so the cloud schema must
be applied and inspected on an isolated target before migration approval.

## Alembic finding

`migrations/versions/20261208_01_initial_schema.py` calls
`Base.metadata.create_all()` using the current ORM metadata. Revisions
`20261208_03` through `20261208_09` then add fields that are already present in
that current metadata. `alembic upgrade head --sql` therefore generated duplicate
column operations for resume, matching, ranking, anomaly, recommendation,
skill-gap, roadmap and report tables.

This does not damage the already verified local database at head, but it blocks a
clean target from being initialized by the historical chain without an approved
repair or snapshot procedure. The Phase 16A-1 schema handoff is an explicit
snapshot of the live database and sets the verified Alembic marker only for an
empty target. No existing migration was modified.

## Connection recommendation

For the long-running FastAPI backend, prefer a Supabase direct TLS PostgreSQL
connection when the deployment network supports the target IP version. Use a
bounded SQLAlchemy/Psycopg application pool with connection pre-ping and recycle
settings appropriate to the deployment.

If the deployment is IPv4-only, use the Supabase shared session pooler. Do not use
the shared transaction pooler for the current backend until prepared-statement
behavior, session state and pooling settings are explicitly configured and tested.
Native `pg_dump`/restore and migration operations should use a direct connection
where reachable.

Require encrypted connections at minimum (`sslmode=require`) and prefer server
certificate verification (`sslmode=verify-full` with the pinned Supabase CA
certificate). Never put a database URL containing a password in a report, command
history, frontend environment, or tracked file.

Official references reviewed on 2026-12-11:

- [Supabase: Connect to your database](https://supabase.com/docs/guides/database/connecting-to-postgres)
- [Supabase: Connection pooling and limits](https://supabase.com/docs/guides/database/connecting-to-postgres/pooling-and-limits)
- [Supabase: Postgres extensions](https://supabase.com/docs/guides/database/extensions)
- [Supabase: Row Level Security](https://supabase.com/docs/guides/database/postgres/row-level-security)

## Remaining checks

- Apply the generated schema to an isolated PostgreSQL 17.12-compatible target.
- Compare target columns, indexes, foreign keys, unique constraints, RLS state,
  and Alembic revision with `reports/cloud_schema_inventory_v1.json`.
- Test the selected connection mode with TLS verification and the actual runtime
  role before any application configuration change.

