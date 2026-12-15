"""Add hashed local email verification and password recovery tokens."""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


revision = "20261211_11"
down_revision = "20261211_10"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "email_auth_tokens",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("purpose", sa.String(length=32), nullable=False),
        sa.Column("token_hash", sa.String(length=64), nullable=False),
        sa.Column("email_key_hash", sa.String(length=64), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("used_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.UniqueConstraint("token_hash", name="uq_email_auth_tokens_token_hash"),
    )
    op.create_index("ix_email_auth_tokens_user_id", "email_auth_tokens", ["user_id"])
    op.create_index("ix_email_auth_tokens_token_hash", "email_auth_tokens", ["token_hash"])
    op.create_index("ix_email_auth_tokens_email_key_hash", "email_auth_tokens", ["email_key_hash"])
    op.create_index("ix_email_auth_tokens_expires_at", "email_auth_tokens", ["expires_at"])
    op.create_index("ix_email_auth_tokens_email_purpose_created", "email_auth_tokens", ["email_key_hash", "purpose", "created_at"])
    op.execute("ALTER TABLE public.email_auth_tokens ENABLE ROW LEVEL SECURITY")
    op.execute(
        """
        DO $phase16c_email_security$
        DECLARE role_name text;
        BEGIN
            FOREACH role_name IN ARRAY ARRAY['public', 'anon', 'authenticated'] LOOP
                IF role_name = 'public' OR EXISTS (SELECT 1 FROM pg_roles WHERE rolname = role_name) THEN
                    EXECUTE format('REVOKE ALL PRIVILEGES ON TABLE public.email_auth_tokens FROM %I', role_name);
                END IF;
            END LOOP;
            IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'cv_analyzer_app') THEN
                EXECUTE 'GRANT SELECT, INSERT, UPDATE, DELETE ON TABLE public.email_auth_tokens TO cv_analyzer_app';
                EXECUTE 'CREATE POLICY backend_only ON public.email_auth_tokens TO cv_analyzer_app USING (true) WITH CHECK (true)';
            END IF;
        END
        $phase16c_email_security$;
        """
    )


def downgrade() -> None:
    op.drop_index("ix_email_auth_tokens_email_purpose_created", table_name="email_auth_tokens")
    op.drop_index("ix_email_auth_tokens_expires_at", table_name="email_auth_tokens")
    op.drop_index("ix_email_auth_tokens_email_key_hash", table_name="email_auth_tokens")
    op.drop_index("ix_email_auth_tokens_token_hash", table_name="email_auth_tokens")
    op.drop_index("ix_email_auth_tokens_user_id", table_name="email_auth_tokens")
    op.drop_table("email_auth_tokens")
