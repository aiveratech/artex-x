from datetime import UTC, datetime

from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.database import Base
from app.models import AssessmentTask, Asset, AuditEvent, Project, User
from app.worker import DISABLED_SUMMARY, process_next_task


def test_worker_blocks_tasks_in_fifo_order_without_target_interaction() -> None:
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    try:
        with Session(engine) as db:
            user = User(email="worker@example.test", password_hash="not-used")
            db.add(user)
            db.flush()
            project = Project(owner_id=user.id, name="Worker test")
            db.add(project)
            db.flush()
            asset = Asset(project_id=project.id, kind="domain", identifier="example.test")
            db.add(asset)
            db.flush()
            older_task = AssessmentTask(
                project_id=project.id,
                asset_id=asset.id,
                requested_by=user.id,
                task_type="inventory",
                status="queued",
                created_at=datetime(2026, 1, 1, tzinfo=UTC),
            )
            newer_task = AssessmentTask(
                project_id=project.id,
                asset_id=asset.id,
                requested_by=user.id,
                task_type="source_review",
                status="queued",
                created_at=datetime(2026, 1, 2, tzinfo=UTC),
            )
            db.add_all([newer_task, older_task])
            db.commit()
            older_id = older_task.id
            newer_id = newer_task.id

            processed = process_next_task(db)

            assert processed is not None
            assert processed.id == older_id
            assert processed.status == "blocked"
            assert processed.finished_at is not None
            assert processed.result_summary == DISABLED_SUMMARY
            event = db.scalar(
                select(AuditEvent).where(
                    AuditEvent.resource_id == older_id,
                    AuditEvent.event_type == "assessment_task.blocked",
                )
            )
            assert event is not None
            assert event.details == {"reason": "execution_adapter_disabled"}

            second = process_next_task(db)
            assert second is not None
            assert second.id == newer_id
            assert second.status == "blocked"
            assert process_next_task(db) is None
    finally:
        Base.metadata.drop_all(engine)
        engine.dispose()
