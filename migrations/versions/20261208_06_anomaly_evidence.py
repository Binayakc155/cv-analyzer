"""Add versioned anomaly evidence and explicit application authorization."""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "20261208_06"
down_revision = "20261208_05"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("anomaly_results", sa.Column("application_id", postgresql.UUID(as_uuid=True), nullable=True))
    op.add_column("anomaly_results", sa.Column("extraction_version", sa.String(length=128), nullable=True))
    op.add_column("anomaly_results", sa.Column("resume_version", sa.Integer(), nullable=True))
    op.add_column("anomaly_results", sa.Column("reference_date", sa.DateTime(timezone=True), nullable=True))
    op.add_column("anomaly_results", sa.Column("stale", sa.Boolean(), nullable=False, server_default=sa.text("false")))
    op.add_column("anomaly_results", sa.Column("stale_reason", sa.String(length=255), nullable=True))
    op.create_foreign_key("fk_anomaly_results_application_id", "anomaly_results", "applications", ["application_id"], ["id"], ondelete="SET NULL")
    op.create_index("ix_anomaly_results_application_id", "anomaly_results", ["application_id"])
    op.create_index("ix_anomaly_results_stale", "anomaly_results", ["stale"])


def downgrade() -> None:
    op.drop_index("ix_anomaly_results_stale", table_name="anomaly_results")
    op.drop_index("ix_anomaly_results_application_id", table_name="anomaly_results")
    op.drop_constraint("fk_anomaly_results_application_id", "anomaly_results", type_="foreignkey")
    op.drop_column("anomaly_results", "stale_reason")
    op.drop_column("anomaly_results", "stale")
    op.drop_column("anomaly_results", "reference_date")
    op.drop_column("anomaly_results", "resume_version")
    op.drop_column("anomaly_results", "extraction_version")
    op.drop_column("anomaly_results", "application_id")
