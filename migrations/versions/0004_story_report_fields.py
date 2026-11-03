"""Store the BRD Sheet 1 fields on each published story snapshot."""

import sqlalchemy as sa
from alembic import op

revision = "0004"
down_revision = "0003"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "story_domains",
        sa.Column(
            "collected_date", sa.String(), nullable=False, server_default="[Chưa có thông tin]"
        ),
    )
    op.add_column(
        "story_domains",
        sa.Column("independent_sources", sa.Integer(), nullable=False, server_default="0"),
    )
    for name in ("flag_reasons", "product_specs", "highlights", "contradictions"):
        op.add_column(
            "story_domains", sa.Column(name, sa.JSON(), nullable=False, server_default="[]")
        )


def downgrade() -> None:
    raise RuntimeError("Destructive downgrade requires explicit approval")
