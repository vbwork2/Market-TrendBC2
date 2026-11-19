"""Add personal assistant tables without changing existing data."""

import sqlalchemy as sa
from alembic import op

revision = "0010"
down_revision = "0009"
branch_labels = None
depends_on = None

TIMESTAMP = sa.DateTime(timezone=True)


def upgrade() -> None:
    op.create_table(
        "user_profiles",
        sa.Column("user_name", sa.String(), primary_key=True),
        sa.Column("roles", sa.JSON(), nullable=False),
        sa.Column("domains", sa.JSON(), nullable=False),
        sa.Column("countries", sa.JSON(), nullable=False),
        sa.Column("fact_kinds", sa.JSON(), nullable=False),
        sa.Column("detail", sa.String()),
        sa.Column("updated_at", TIMESTAMP, nullable=False),
    )
    op.create_table(
        "user_events",
        sa.Column("id", sa.String(), primary_key=True),
        sa.Column("user_name", sa.String(), nullable=False),
        sa.Column("kind", sa.String(), nullable=False),
        sa.Column("target", sa.String(), nullable=False),
        sa.Column("facets", sa.JSON(), nullable=False),
        sa.Column("created_at", TIMESTAMP, nullable=False),
    )
    op.create_index("ix_user_events_user_time", "user_events", ["user_name", "created_at"])
    op.create_index("ix_user_events_created_at", "user_events", ["created_at"])
    op.create_table(
        "user_visits",
        sa.Column("user_name", sa.String(), primary_key=True),
        sa.Column("previous_at", TIMESTAMP),
        sa.Column("current_at", TIMESTAMP, nullable=False),
    )
    op.create_table(
        "watched_questions",
        sa.Column("id", sa.String(), primary_key=True),
        sa.Column("user_name", sa.String(), nullable=False),
        sa.Column("question", sa.Text(), nullable=False),
        sa.Column("context", sa.JSON(), nullable=False),
        sa.Column("status", sa.String(), nullable=False),
        sa.Column("answer", sa.JSON()),
        sa.Column("answer_digest", sa.String(), nullable=False),
        sa.Column("checked_run_id", sa.String()),
        sa.Column("created_at", TIMESTAMP, nullable=False),
        sa.Column("answered_at", TIMESTAMP),
        sa.Column("expires_at", TIMESTAMP, nullable=False),
    )
    op.create_index("ix_watched_questions_user_name", "watched_questions", ["user_name"])
    op.create_index("ix_watched_questions_expires_at", "watched_questions", ["expires_at"])
    op.create_table(
        "topic_summaries",
        sa.Column("id", sa.String(), primary_key=True),
        sa.Column("topic_id", sa.String(), nullable=False),
        sa.Column("domain_id", sa.String(), nullable=False),
        sa.Column("run_id", sa.String(), nullable=False),
        sa.Column("week", sa.String(), nullable=False),
        sa.Column("sentences", sa.JSON(), nullable=False),
        sa.Column("status", sa.String(), nullable=False),
        sa.Column("model", sa.String(), nullable=False),
        sa.Column("prompt_version", sa.String(), nullable=False),
        sa.Column("cost", sa.Float(), nullable=False),
        sa.Column("created_at", TIMESTAMP, nullable=False),
        sa.UniqueConstraint("topic_id", "domain_id", "run_id"),
    )
    op.create_table(
        "summary_reads",
        sa.Column("user_name", sa.String(), primary_key=True),
        sa.Column("topic_id", sa.String(), primary_key=True),
        sa.Column(
            "summary_id",
            sa.String(),
            sa.ForeignKey("topic_summaries.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("read_at", TIMESTAMP, nullable=False),
    )


def downgrade() -> None:
    for table in (
        "summary_reads",
        "topic_summaries",
        "watched_questions",
        "user_visits",
        "user_events",
        "user_profiles",
    ):
        op.drop_table(table)
