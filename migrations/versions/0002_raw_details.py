"""Preserve collection metadata for reproducible offline review and reruns."""

import sqlalchemy as sa
from alembic import op

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "raw_documents", sa.Column("details", sa.JSON(), nullable=False, server_default="{}")
    )


def downgrade() -> None:
    raise RuntimeError("Destructive downgrade requires explicit approval")
