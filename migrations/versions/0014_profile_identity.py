"""Store personal information on the authenticated profile."""

import sqlalchemy as sa
from alembic import op

revision = "0014"
down_revision = "0013"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "user_profiles", sa.Column("full_name", sa.String(), server_default="", nullable=False)
    )
    op.add_column(
        "user_profiles", sa.Column("display_name", sa.String(), server_default="", nullable=False)
    )


def downgrade() -> None:
    op.drop_column("user_profiles", "display_name")
    op.drop_column("user_profiles", "full_name")
