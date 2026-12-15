-- CV Analyzer AI Phase 16A-1 security baseline (approval-gated; not executed by Codex).
--
-- This script contains no passwords, API keys, JWTs, user records, resume data,
-- CREATE ROLE ... PASSWORD statements, or Supabase service keys.
-- Execute only as the approved database owner after the cloud role and RLS
-- transaction-context design have been reviewed. The application currently
-- enforces authorization in FastAPI; these deny-by-default Data API controls
-- must not be replaced with permissive policies merely to restore access.

BEGIN;

-- The FastAPI backend is the only intended application data access path during
-- this migration. Do not expose private tables through anon/authenticated roles.
REVOKE ALL PRIVILEGES ON SCHEMA public FROM PUBLIC;
REVOKE ALL PRIVILEGES ON ALL TABLES IN SCHEMA public FROM PUBLIC;
REVOKE ALL PRIVILEGES ON ALL SEQUENCES IN SCHEMA public FROM PUBLIC;
REVOKE ALL PRIVILEGES ON ALL FUNCTIONS IN SCHEMA public FROM PUBLIC;

DO $phase16a1$
DECLARE
    role_name text;
BEGIN
    FOREACH role_name IN ARRAY ARRAY['anon', 'authenticated'] LOOP
        IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = role_name) THEN
            EXECUTE format('REVOKE ALL PRIVILEGES ON SCHEMA public FROM %I', role_name);
            EXECUTE format('REVOKE ALL PRIVILEGES ON ALL TABLES IN SCHEMA public FROM %I', role_name);
            EXECUTE format('REVOKE ALL PRIVILEGES ON ALL SEQUENCES IN SCHEMA public FROM %I', role_name);
            EXECUTE format('REVOKE ALL PRIVILEGES ON ALL FUNCTIONS IN SCHEMA public FROM %I', role_name);
        END IF;
    END LOOP;
END
$phase16a1$;

-- Prevent future objects created by this schema owner from inheriting public or
-- Data API access. Explicit runtime grants are intentionally deferred.
ALTER DEFAULT PRIVILEGES IN SCHEMA public REVOKE ALL PRIVILEGES ON TABLES FROM PUBLIC;
ALTER DEFAULT PRIVILEGES IN SCHEMA public REVOKE ALL PRIVILEGES ON SEQUENCES FROM PUBLIC;
ALTER DEFAULT PRIVILEGES IN SCHEMA public REVOKE ALL PRIVILEGES ON FUNCTIONS FROM PUBLIC;

DO $phase16a1_rls$
DECLARE
    table_name text;
BEGIN
    FOR table_name IN
        SELECT tablename
        FROM pg_catalog.pg_tables
        WHERE schemaname = 'public'
          AND tablename <> 'alembic_version'
    LOOP
        EXECUTE format('ALTER TABLE public.%I ENABLE ROW LEVEL SECURITY', table_name);
    END LOOP;
END
$phase16a1_rls$;

-- No policies are created here. Until a future phase maps the application's
-- authenticated identity into transaction-local claims and tests every policy,
-- RLS is intentionally deny-by-default for Data API roles. Do not grant
-- BYPASSRLS to the runtime role and never expose a service key in the browser.

COMMIT;
