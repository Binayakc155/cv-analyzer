"""Add explicit resume sharing and ranking provenance for Phase 12G."""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "20261208_05"
down_revision = "20261208_04"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("applications", sa.Column("resume_id", postgresql.UUID(as_uuid=True), nullable=True))
    op.add_column("applications", sa.Column("shared_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=True))
    op.add_column("applications", sa.Column("withdrawn_at", sa.DateTime(timezone=True), nullable=True))
    op.create_foreign_key("fk_applications_resume_id", "applications", "resumes", ["resume_id"], ["id"], ondelete="RESTRICT")
    op.create_index("ix_applications_resume_id", "applications", ["resume_id"])
    op.add_column("ranking_runs", sa.Column("top_k", sa.Integer(), nullable=False, server_default="50"))
    op.add_column("ranking_results", sa.Column("application_id", postgresql.UUID(as_uuid=True), nullable=True))
    op.add_column("ranking_results", sa.Column("retrieval_rank", sa.Integer(), nullable=True))
    op.create_foreign_key("fk_ranking_results_application_id", "ranking_results", "applications", ["application_id"], ["id"], ondelete="SET NULL")
    op.create_index("ix_ranking_results_application_id", "ranking_results", ["application_id"])
    op.execute("UPDATE applications SET shared_at = COALESCE(created_at, now()) WHERE shared_at IS NULL")
    op.alter_column("applications", "shared_at", nullable=False)


def downgrade() -> None:
    op.drop_index("ix_ranking_results_application_id", table_name="ranking_results")
    op.drop_constraint("fk_ranking_results_application_id", "ranking_results", type_="foreignkey")
    op.drop_column("ranking_results", "retrieval_rank")
    op.drop_column("ranking_results", "application_id")
    op.drop_column("ranking_runs", "top_k")
    op.drop_index("ix_applications_resume_id", table_name="applications")
    op.drop_constraint("fk_applications_resume_id", "applications", type_="foreignkey")
    op.drop_column("applications", "withdrawn_at")
    op.drop_column("applications", "shared_at")
    op.drop_column("applications", "resume_id")
