"""Add worker completion metadata to assessment tasks."""

from alembic import op
import sqlalchemy as sa

revision = "0004_task_worker_metadata"
down_revision = "0003_assessment_tasks"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("assessment_tasks", sa.Column("finished_at", sa.DateTime(timezone=True), nullable=True))
    op.add_column("assessment_tasks", sa.Column("result_summary", sa.String(500), nullable=True))


def downgrade() -> None:
    op.drop_column("assessment_tasks", "result_summary")
    op.drop_column("assessment_tasks", "finished_at")
