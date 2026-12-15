"""Add explicit Supabase Auth to application-user identity mappings."""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


revision = "20261211_10"
down_revision = "20261208_09"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "supabase_identity_links",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("provider", sa.String(length=32), nullable=False, server_default="supabase"),
        sa.Column("provider_subject", sa.String(length=128), nullable=False),
        sa.Column("application_user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("provider_email", sa.String(length=320), nullable=True),
        sa.Column("email_verified_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["application_user_id"], ["users.id"], ondelete="CASCADE"),
        sa.UniqueConstraint("provider", "provider_subject", name="uq_supabase_identity_provider_subject"),
        sa.UniqueConstraint("provider", "application_user_id", name="uq_supabase_identity_application_user"),
    )
    op.create_index("ix_supabase_identity_links_application_user_id", "supabase_identity_links", ["application_user_id"])
    op.execute("ALTER TABLE public.supabase_identity_links ENABLE ROW LEVEL SECURITY")
    op.execute(
        """
        DO $phase16b_identity_security$
        DECLARE role_name text;
        BEGIN
            FOREACH role_name IN ARRAY ARRAY['public', 'anon', 'authenticated'] LOOP
                IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = role_name) THEN
                    EXECUTE format('REVOKE ALL PRIVILEGES ON TABLE public.supabase_identity_links FROM %I', role_name);
                END IF;
            END LOOP;
            IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'cv_analyzer_app') THEN
                EXECUTE 'GRANT SELECT, INSERT, UPDATE, DELETE ON TABLE public.supabase_identity_links TO cv_analyzer_app';
                EXECUTE 'CREATE POLICY backend_only ON public.supabase_identity_links TO cv_analyzer_app USING (true) WITH CHECK (true)';
            END IF;
        END
        $phase16b_identity_security$;
        """
    )


def downgrade() -> None:
    op.drop_index("ix_supabase_identity_links_application_user_id", table_name="supabase_identity_links")
    op.drop_table("supabase_identity_links")
