"""Add workspace profile settings and register existing assistant identities."""

import sqlalchemy as sa
from alembic import op

revision = "0012"
down_revision = "0011_market_summaries"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "user_profiles",
        sa.Column("watched_entities", sa.JSON(), server_default="[]", nullable=False),
    )
    op.add_column(
        "user_profiles",
        sa.Column("report_audience", sa.String(), server_default="", nullable=False),
    )
    op.add_column(
        "user_profiles", sa.Column("report_group", sa.String(), server_default="", nullable=False)
    )

    profiles = sa.table(
        "user_profiles",
        sa.column("user_name", sa.String()),
        sa.column("roles", sa.JSON()),
        sa.column("domains", sa.JSON()),
        sa.column("countries", sa.JSON()),
        sa.column("fact_kinds", sa.JSON()),
        sa.column("updated_at", sa.DateTime(timezone=True)),
    )
    legacy = sa.union(
        *(
            sa.select(sa.table(name, sa.column("user_name", sa.String())).c.user_name)
            for name in (
                "chat_sessions",
                "chat_memories",
                "user_events",
                "user_visits",
                "watched_questions",
                "summary_reads",
            )
        )
    ).subquery()
    empty = sa.literal_column("'[]'")
    op.execute(
        profiles.insert().from_select(
            ["user_name", "roles", "domains", "countries", "fact_kinds", "updated_at"],
            sa.select(legacy.c.user_name, empty, empty, empty, empty, sa.func.now()).where(
                sa.func.trim(legacy.c.user_name) != "",
                legacy.c.user_name.not_in(sa.select(profiles.c.user_name)),
            ),
        )
    )


def downgrade() -> None:
    for name in ("report_group", "report_audience", "watched_entities"):
        op.drop_column("user_profiles", name)
