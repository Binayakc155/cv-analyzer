-- Phase 17B-0 proposed reconciliation only; NOT EXECUTED.
-- Apply only after the approved PostgreSQL 17 baseline is installed and the
-- target role/RLS/grant review is complete.
-- This preserves local email verification/password-recovery functionality.

BEGIN;

CREATE TABLE public.email_auth_tokens (
    id uuid PRIMARY KEY NOT NULL,
    user_id uuid NOT NULL,
    purpose varchar(32) NOT NULL,
    token_hash varchar(64) NOT NULL,
    email_key_hash varchar(64) NOT NULL,
    expires_at timestamp with time zone NOT NULL,
    used_at timestamp with time zone NULL,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    CONSTRAINT email_auth_tokens_user_id_fkey
        FOREIGN KEY (user_id) REFERENCES public.users(id) ON DELETE CASCADE,
    CONSTRAINT uq_email_auth_tokens_token_hash UNIQUE (token_hash)
);

CREATE INDEX ix_email_auth_tokens_user_id ON public.email_auth_tokens (user_id);
CREATE INDEX ix_email_auth_tokens_token_hash ON public.email_auth_tokens (token_hash);
CREATE INDEX ix_email_auth_tokens_email_key_hash ON public.email_auth_tokens (email_key_hash);
CREATE INDEX ix_email_auth_tokens_expires_at ON public.email_auth_tokens (expires_at);
CREATE INDEX ix_email_auth_tokens_email_purpose_created
    ON public.email_auth_tokens (email_key_hash, purpose, created_at);

ALTER TABLE public.email_auth_tokens ENABLE ROW LEVEL SECURITY;
REVOKE ALL PRIVILEGES ON TABLE public.email_auth_tokens FROM PUBLIC;
DO $$
BEGIN
    IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'anon') THEN
        REVOKE ALL PRIVILEGES ON TABLE public.email_auth_tokens FROM anon;
    END IF;
    IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'authenticated') THEN
        REVOKE ALL PRIVILEGES ON TABLE public.email_auth_tokens FROM authenticated;
    END IF;
END
$$;
GRANT SELECT, INSERT, UPDATE, DELETE ON TABLE public.email_auth_tokens TO cv_analyzer_app;

CREATE POLICY backend_only ON public.email_auth_tokens
    TO cv_analyzer_app USING (true) WITH CHECK (true);

COMMIT;
