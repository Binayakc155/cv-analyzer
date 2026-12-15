-- Phase 16B-2 cloud migration preview only. Not applied.
-- Apply only after explicit approval and an isolated rollback test.
-- No passwords, API keys, Auth users or personal records are included.

BEGIN;

CREATE TABLE public.supabase_identity_links (
    id uuid PRIMARY KEY NOT NULL,
    provider varchar(32) NOT NULL DEFAULT 'supabase',
    provider_subject varchar(128) NOT NULL,
    application_user_id uuid NOT NULL REFERENCES public.users(id) ON DELETE CASCADE,
    provider_email varchar(320),
    email_verified_at timestamptz,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now(),
    CONSTRAINT uq_supabase_identity_provider_subject UNIQUE (provider, provider_subject),
    CONSTRAINT uq_supabase_identity_application_user UNIQUE (provider, application_user_id)
);

CREATE INDEX ix_supabase_identity_links_application_user_id
    ON public.supabase_identity_links (application_user_id);

ALTER TABLE public.supabase_identity_links ENABLE ROW LEVEL SECURITY;
REVOKE ALL PRIVILEGES ON TABLE public.supabase_identity_links FROM PUBLIC;
REVOKE ALL PRIVILEGES ON TABLE public.supabase_identity_links FROM anon;
REVOKE ALL PRIVILEGES ON TABLE public.supabase_identity_links FROM authenticated;
GRANT SELECT, INSERT, UPDATE, DELETE ON TABLE public.supabase_identity_links TO cv_analyzer_app;
CREATE POLICY backend_only ON public.supabase_identity_links
    TO cv_analyzer_app USING (true) WITH CHECK (true);

-- Keep the application migration baseline consistent with the approved local revision.
UPDATE public.alembic_version
SET version_num = '20261211_10'
WHERE version_num = '20261208_09';

COMMIT;

-- Rollback preview (run as a separate reviewed transaction only if the table has no approved data):
-- BEGIN;
-- UPDATE public.alembic_version SET version_num = '20261208_09' WHERE version_num = '20261211_10';
-- DROP TABLE public.supabase_identity_links;
-- COMMIT;
