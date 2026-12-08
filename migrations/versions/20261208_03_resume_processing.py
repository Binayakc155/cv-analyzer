"""Add secure resume processing metadata for Phase 12E."""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "20261208_03"
down_revision = "20261208_02"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("resumes", sa.Column("file_size_bytes", sa.Integer(), nullable=False, server_default="0"))
    op.add_column("resumes", sa.Column("human_review_status", sa.String(length=32), nullable=False, server_default="pending"))
    op.add_column("resumes", sa.Column("processing_error", sa.Text(), nullable=True))
    op.add_column("resume_extractions", sa.Column("extracted_text", sa.Text(), nullable=True))
    op.add_column("resume_extractions", sa.Column("model_provenance", postgresql.JSONB(), nullable=True))
    op.add_column("resume_extractions", sa.Column("processing_seconds", sa.Float(), nullable=True))
    op.alter_column("resume_extractions", "model_provenance", nullable=False, server_default=sa.text("'{}'::jsonb"))


def downgrade() -> None:
    op.drop_column("resume_extractions", "processing_seconds")
    op.drop_column("resume_extractions", "model_provenance")
    op.drop_column("resume_extractions", "extracted_text")
    op.drop_column("resumes", "processing_error")
    op.drop_column("resumes", "human_review_status")
    op.drop_column("resumes", "file_size_bytes")
