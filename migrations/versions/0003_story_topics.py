"""Store controlled trend topics on each published story snapshot."""

import sqlalchemy as sa
from alembic import op

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "story_domains", sa.Column("topics", sa.JSON(), nullable=False, server_default="[]")
    )


def downgrade() -> None:
    raise RuntimeError("Destructive downgrade requires explicit approval")
