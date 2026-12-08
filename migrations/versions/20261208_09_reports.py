"""Add report format, provenance, file metadata, and stale state."""
from alembic import op
import sqlalchemy as sa

revision = "20261208_09"
down_revision = "20261208_08"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("reports", sa.Column("report_format", sa.String(length=16), nullable=False, server_default="json"))
    op.add_column("reports", sa.Column("status", sa.String(length=32), nullable=False, server_default="completed"))
    op.add_column("reports", sa.Column("source_ids", sa.JSON(), nullable=False, server_default="{}"))
    op.add_column("reports", sa.Column("authorization_scope", sa.JSON(), nullable=False, server_default="{}"))
    op.add_column("reports", sa.Column("source_versions", sa.JSON(), nullable=False, server_default="{}"))
    op.add_column("reports", sa.Column("content_sha256", sa.String(length=64), nullable=True))
    op.add_column("reports", sa.Column("file_size_bytes", sa.Integer(), nullable=True))
    op.add_column("reports", sa.Column("content_type", sa.String(length=127), nullable=True))
    op.add_column("reports", sa.Column("stale", sa.Boolean(), nullable=False, server_default=sa.text("false")))
    op.add_column("reports", sa.Column("stale_reason", sa.String(length=255), nullable=True))
    op.create_index("ix_reports_status", "reports", ["status"])
    op.create_index("ix_reports_stale", "reports", ["stale"])


def downgrade() -> None:
    op.drop_index("ix_reports_stale", table_name="reports")
    op.drop_index("ix_reports_status", table_name="reports")
    for name in ("stale_reason", "stale", "content_type", "file_size_bytes", "content_sha256", "source_versions", "authorization_scope", "source_ids", "status", "report_format"):
        op.drop_column("reports", name)
