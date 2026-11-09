"""Reserve weekly delivery before transport to prevent duplicate sends after a crash."""

import sqlalchemy as sa
from alembic import op

revision = "0007"
down_revision = "0006"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "report_deliveries", sa.Column("status", sa.String(), nullable=False, server_default="sent")
    )


def downgrade() -> None:
    raise RuntimeError("Destructive downgrade requires explicit approval")
