"""Add job metadata and standalone resume/JD matching provenance for Phase 12F."""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "20261208_04"
down_revision = "20261208_03"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("resumes", sa.Column("content_version", sa.Integer(), nullable=False, server_default="1"))
    op.add_column("jobs", sa.Column("location", sa.String(length=200), nullable=True))
    op.add_column("jobs", sa.Column("employment_type", sa.String(length=64), nullable=True))
    op.add_column("jobs", sa.Column("content_version", sa.Integer(), nullable=False, server_default="1"))
    op.alter_column("match_results", "application_id", nullable=True)
    op.add_column("match_results", sa.Column("resume_id", postgresql.UUID(as_uuid=True), nullable=True))
    op.add_column("match_results", sa.Column("job_id", postgresql.UUID(as_uuid=True), nullable=True))
    op.add_column("match_results", sa.Column("resume_version", sa.Integer(), nullable=True))
    op.add_column("match_results", sa.Column("job_version", sa.Integer(), nullable=True))
    op.create_foreign_key("fk_match_results_resume_id", "match_results", "resumes", ["resume_id"], ["id"], ondelete="CASCADE")
    op.create_foreign_key("fk_match_results_job_id", "match_results", "jobs", ["job_id"], ["id"], ondelete="CASCADE")
    op.create_index("ix_match_results_resume_id", "match_results", ["resume_id"])
    op.create_index("ix_match_results_job_id", "match_results", ["job_id"])


def downgrade() -> None:
    op.drop_index("ix_match_results_job_id", table_name="match_results")
    op.drop_index("ix_match_results_resume_id", table_name="match_results")
    op.drop_constraint("fk_match_results_job_id", "match_results", type_="foreignkey")
    op.drop_constraint("fk_match_results_resume_id", "match_results", type_="foreignkey")
    op.drop_column("match_results", "job_version")
    op.drop_column("match_results", "resume_version")
    op.drop_column("match_results", "job_id")
    op.drop_column("match_results", "resume_id")
    op.alter_column("match_results", "application_id", nullable=False)
    op.drop_column("jobs", "content_version")
    op.drop_column("jobs", "employment_type")
    op.drop_column("jobs", "location")
    op.drop_column("resumes", "content_version")
