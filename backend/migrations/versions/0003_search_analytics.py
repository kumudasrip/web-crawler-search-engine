"""add persisted search analytics events

Revision ID: 0003_search_analytics
Revises: 0002_reliable_crawl_tracking
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0003_search_analytics"
down_revision: Union[str, None] = "0002_reliable_crawl_tracking"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "search_analytics",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("query", sa.Text(), nullable=False),
        sa.Column("result_count", sa.Integer(), nullable=False),
        sa.Column("latency_ms", sa.Integer(), nullable=False),
        sa.Column(
            "event_time",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "idx_search_analytics_event_time",
        "search_analytics",
        ["event_time"],
        unique=False,
    )
    op.create_index(
        "idx_search_analytics_query", "search_analytics", ["query"], unique=False
    )


def downgrade() -> None:
    op.drop_index("idx_search_analytics_query", table_name="search_analytics")
    op.drop_index("idx_search_analytics_event_time", table_name="search_analytics")
    op.drop_table("search_analytics")
