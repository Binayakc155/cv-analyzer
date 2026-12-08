"""Create the Phase 12C initial schema."""
from alembic import op
from app.database.session import Base
from app import models  # noqa: F401

revision = "20261208_01"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    Base.metadata.create_all(op.get_bind())


def downgrade() -> None:
    Base.metadata.drop_all(op.get_bind())
