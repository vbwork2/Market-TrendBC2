"""Add verified weekly market summaries."""

import sqlalchemy as sa
from alembic import op

revision = "0011_market_summaries"
down_revision = "0010"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "market_summaries",
        sa.Column("id", sa.String(), primary_key=True),
        sa.Column("week", sa.String(), nullable=False),
        sa.Column("signature", sa.String(), nullable=False),
        sa.Column("run_ids", sa.JSON(), nullable=False),
        sa.Column("payload", sa.JSON(), nullable=False),
        sa.Column("model", sa.String(), nullable=False),
        sa.Column("prompt_version", sa.String(), nullable=False),
        sa.Column("cost", sa.Float(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("week", "signature"),
    )


def downgrade() -> None:
    op.drop_table("market_summaries")
