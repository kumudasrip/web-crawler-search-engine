"""add background worker metadata to crawl jobs

Revision ID: 0004_background_crawl_jobs
Revises: 0003_search_analytics
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "0004_background_crawl_jobs"
down_revision: Union[str, None] = "0003_search_analytics"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "crawl_jobs", sa.Column("queue_job_id", sa.String(length=128), nullable=True)
    )
    op.add_column(
        "crawl_jobs",
        sa.Column("attempt_count", sa.Integer(), server_default="0", nullable=False),
    )
    op.add_column("crawl_jobs", sa.Column("last_error", sa.Text(), nullable=True))
    op.add_column(
        "crawl_jobs",
        sa.Column("worker_started_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_unique_constraint(
        "uq_crawl_jobs_queue_job_id", "crawl_jobs", ["queue_job_id"]
    )


def downgrade() -> None:
    op.drop_constraint("uq_crawl_jobs_queue_job_id", "crawl_jobs", type_="unique")
    op.drop_column("crawl_jobs", "worker_started_at")
    op.drop_column("crawl_jobs", "last_error")
    op.drop_column("crawl_jobs", "attempt_count")
    op.drop_column("crawl_jobs", "queue_job_id")
