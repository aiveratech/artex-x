"""Safe queue consumer.

This worker deliberately performs no network requests and invokes no scanner.
Until a reviewed execution adapter is implemented, queued tasks are moved to
'blocked' with an auditable explanation rather than touching their target.
"""

from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import SessionLocal
from app.models import AssessmentTask, AuditEvent


DISABLED_SUMMARY = (
    "Execution is disabled: no assessment adapter is configured. "
    "No network request or target interaction was performed."
)


def process_next_task(db: Session) -> AssessmentTask | None:
    task = db.scalar(
        select(AssessmentTask)
        .where(AssessmentTask.status == "queued")
        .order_by(AssessmentTask.created_at.asc(), AssessmentTask.id.asc())
        .with_for_update(skip_locked=True)
        .limit(1)
    )
    if task is None:
        return None

    now = datetime.now(UTC)
    task.status = "blocked"
    task.finished_at = now
    task.updated_at = now
    task.result_summary = DISABLED_SUMMARY
    db.add(
        AuditEvent(
            actor_id=None,
            project_id=task.project_id,
            event_type="assessment_task.blocked",
            resource_type="assessment_task",
            resource_id=task.id,
            details={"reason": "execution_adapter_disabled"},
        )
    )
    db.commit()
    db.refresh(task)
    return task


def run_once() -> bool:
    with SessionLocal() as db:
        return process_next_task(db) is not None


if __name__ == "__main__":
    processed = run_once()
    print("Processed one queued task." if processed else "No queued tasks.")
