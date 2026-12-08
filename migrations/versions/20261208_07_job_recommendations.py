"""Add versioned recommendation runs and resume provenance."""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "20261208_07"
down_revision = "20261208_06"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("job_recommendations", sa.Column("resume_id", postgresql.UUID(as_uuid=True), nullable=True))
    op.add_column("job_recommendations", sa.Column("run_id", postgresql.UUID(as_uuid=True), nullable=True))
    op.add_column("job_recommendations", sa.Column("rank", sa.Integer(), nullable=True))
    op.add_column("job_recommendations", sa.Column("resume_version", sa.Integer(), nullable=True))
    op.add_column("job_recommendations", sa.Column("job_version", sa.Integer(), nullable=True))
    op.add_column("job_recommendations", sa.Column("catalog_version", sa.String(length=128), nullable=True))
    op.add_column("job_recommendations", sa.Column("stale", sa.Boolean(), nullable=False, server_default=sa.text("false")))
    op.add_column("job_recommendations", sa.Column("stale_reason", sa.String(length=255), nullable=True))
    op.create_foreign_key("fk_job_recommendations_resume_id", "job_recommendations", "resumes", ["resume_id"], ["id"], ondelete="CASCADE")
    op.create_index("ix_job_recommendations_resume_id", "job_recommendations", ["resume_id"])
    op.create_index("ix_job_recommendations_run_id", "job_recommendations", ["run_id"])
    op.create_index("ix_job_recommendations_stale", "job_recommendations", ["stale"])


def downgrade() -> None:
    op.drop_index("ix_job_recommendations_stale", table_name="job_recommendations")
    op.drop_index("ix_job_recommendations_run_id", table_name="job_recommendations")
    op.drop_index("ix_job_recommendations_resume_id", table_name="job_recommendations")
    op.drop_constraint("fk_job_recommendations_resume_id", "job_recommendations", type_="foreignkey")
    for name in ("stale_reason", "stale", "catalog_version", "job_version", "resume_version", "rank", "run_id", "resume_id"):
        op.drop_column("job_recommendations", name)
