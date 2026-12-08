"""Add versioned skill-gap confirmations and roadmap state."""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "20261208_08"
down_revision = "20261208_07"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("skill_gap_results", sa.Column("resume_id", postgresql.UUID(as_uuid=True), nullable=True))
    op.add_column("skill_gap_results", sa.Column("resume_version", sa.Integer(), nullable=True))
    op.add_column("skill_gap_results", sa.Column("job_version", sa.Integer(), nullable=True))
    op.add_column("skill_gap_results", sa.Column("stale", sa.Boolean(), nullable=False, server_default=sa.text("false")))
    op.add_column("skill_gap_results", sa.Column("stale_reason", sa.String(length=255), nullable=True))
    op.create_foreign_key("fk_skill_gap_results_resume_id", "skill_gap_results", "resumes", ["resume_id"], ["id"], ondelete="CASCADE")
    op.create_index("ix_skill_gap_results_resume_id", "skill_gap_results", ["resume_id"])
    op.create_index("ix_skill_gap_results_stale", "skill_gap_results", ["stale"])
    op.create_table(
        "skill_gap_confirmations",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("skill_gap_result_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("skill_key", sa.String(length=200), nullable=False),
        sa.Column("canonical_name", sa.String(length=200), nullable=True),
        sa.Column("decision", sa.String(length=64), nullable=False),
        sa.Column("note", sa.String(length=500), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["skill_gap_result_id"], ["skill_gap_results.id"], ondelete="CASCADE"),
        sa.UniqueConstraint("skill_gap_result_id", "skill_key", name="uq_skill_gap_confirmation_skill"),
    )
    op.create_index("ix_skill_gap_confirmations_result_id", "skill_gap_confirmations", ["skill_gap_result_id"])
    op.add_column("learning_roadmaps", sa.Column("job_id", postgresql.UUID(as_uuid=True), nullable=True))
    op.add_column("learning_roadmaps", sa.Column("resume_version", sa.Integer(), nullable=True))
    op.add_column("learning_roadmaps", sa.Column("job_version", sa.Integer(), nullable=True))
    op.add_column("learning_roadmaps", sa.Column("stale", sa.Boolean(), nullable=False, server_default=sa.text("false")))
    op.add_column("learning_roadmaps", sa.Column("stale_reason", sa.String(length=255), nullable=True))
    op.create_foreign_key("fk_learning_roadmaps_job_id", "learning_roadmaps", "jobs", ["job_id"], ["id"], ondelete="CASCADE")
    op.create_index("ix_learning_roadmaps_job_id", "learning_roadmaps", ["job_id"])
    op.create_index("ix_learning_roadmaps_stale", "learning_roadmaps", ["stale"])


def downgrade() -> None:
    op.drop_index("ix_learning_roadmaps_stale", table_name="learning_roadmaps")
    op.drop_index("ix_learning_roadmaps_job_id", table_name="learning_roadmaps")
    op.drop_constraint("fk_learning_roadmaps_job_id", "learning_roadmaps", type_="foreignkey")
    for name in ("stale_reason", "stale", "job_version", "resume_version", "job_id"):
        op.drop_column("learning_roadmaps", name)
    op.drop_index("ix_skill_gap_confirmations_result_id", table_name="skill_gap_confirmations")
    op.drop_table("skill_gap_confirmations")
    op.drop_index("ix_skill_gap_results_stale", table_name="skill_gap_results")
    op.drop_index("ix_skill_gap_results_resume_id", table_name="skill_gap_results")
    op.drop_constraint("fk_skill_gap_results_resume_id", "skill_gap_results", type_="foreignkey")
    for name in ("stale_reason", "stale", "job_version", "resume_version", "resume_id"):
        op.drop_column("skill_gap_results", name)
