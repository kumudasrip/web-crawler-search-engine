"""add crawl URL tracking and progress counters

Revision ID: 0002_reliable_crawl_tracking
Revises: 0001_initial_schema
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0002_reliable_crawl_tracking"
down_revision: Union[str, None] = "0001_initial_schema"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "crawl_jobs",
        sa.Column(
            "cancel_requested",
            sa.Boolean(),
            server_default=sa.text("false"),
            nullable=False,
        ),
    )
    op.add_column(
        "crawl_jobs",
        sa.Column("discovered_count", sa.Integer(), server_default="0", nullable=False),
    )
    op.add_column(
        "crawl_jobs",
        sa.Column("crawled_count", sa.Integer(), server_default="0", nullable=False),
    )
    op.add_column(
        "crawl_jobs",
        sa.Column("failed_count", sa.Integer(), server_default="0", nullable=False),
    )

    op.create_table(
        "crawl_job_urls",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("job_id", sa.Integer(), nullable=False),
        sa.Column("url_id", sa.Integer(), nullable=False),
        sa.Column("depth", sa.Integer(), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("retries", sa.Integer(), nullable=False),
        sa.Column("last_attempt_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column(
            "added_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(["job_id"], ["crawl_jobs.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["url_id"], ["urls.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("job_id", "url_id", name="crawl_job_urls_unique_job_url"),
    )
    op.create_index(
        "idx_crawl_job_urls_job_id", "crawl_job_urls", ["job_id"], unique=False
    )
    op.create_index(
        "idx_crawl_job_urls_url_id", "crawl_job_urls", ["url_id"], unique=False
    )
    op.create_index(
        "idx_crawl_job_urls_status", "crawl_job_urls", ["status"], unique=False
    )


def downgrade() -> None:
    op.drop_index("idx_crawl_job_urls_status", table_name="crawl_job_urls")
    op.drop_index("idx_crawl_job_urls_url_id", table_name="crawl_job_urls")
    op.drop_index("idx_crawl_job_urls_job_id", table_name="crawl_job_urls")
    op.drop_table("crawl_job_urls")
    op.drop_column("crawl_jobs", "failed_count")
    op.drop_column("crawl_jobs", "crawled_count")
    op.drop_column("crawl_jobs", "discovered_count")
    op.drop_column("crawl_jobs", "cancel_requested")
