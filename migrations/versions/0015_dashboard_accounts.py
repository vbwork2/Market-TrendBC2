"""Store dashboard credentials separately from deletable profile data."""

import sqlalchemy as sa
from alembic import op

revision = "0015"
down_revision = "0014"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "dashboard_accounts",
        sa.Column("user_name", sa.String(16), primary_key=True),
        sa.Column("password_hash", sa.String(128), nullable=False),
        sa.CheckConstraint(
            "user_name IN ('admin', 'demo')", name="ck_dashboard_accounts_user_name"
        ),
    )


def downgrade() -> None:
    op.drop_table("dashboard_accounts")
