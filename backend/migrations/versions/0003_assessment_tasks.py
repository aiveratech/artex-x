"""Add persisted assessment tasks."""

from alembic import op
import sqlalchemy as sa

revision = "0003_assessment_tasks"
down_revision = "0002_user_sessions"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "assessment_tasks",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("project_id", sa.String(36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False),
        sa.Column("asset_id", sa.String(36), sa.ForeignKey("assets.id", ondelete="CASCADE"), nullable=False),
        sa.Column("requested_by", sa.String(36), sa.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("task_type", sa.String(40), nullable=False),
        sa.Column("status", sa.String(20), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("cancelled_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index("ix_assessment_tasks_project_id", "assessment_tasks", ["project_id"])
    op.create_index("ix_assessment_tasks_asset_id", "assessment_tasks", ["asset_id"])
    op.create_index("ix_assessment_tasks_status", "assessment_tasks", ["status"])


def downgrade() -> None:
    op.drop_table("assessment_tasks")
