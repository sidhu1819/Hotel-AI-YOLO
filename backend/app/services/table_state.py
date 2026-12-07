from datetime import datetime, timezone
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import (
    Camera,
    CleaningTask,
    DetectionEvent,
    RestaurantTable,
    TableStatus,
    TaskStatus,
)
from app.schemas.detection import TableDetection
from app.services.realtime import manager

OPEN_TASK_STATES = (TaskStatus.PENDING, TaskStatus.IN_PROGRESS)


# --------------------------------------------------------------------------- #
# Serialization
# --------------------------------------------------------------------------- #
def _iso(value: datetime | None) -> str | None:
    return value.isoformat() if value else None


def serialize_table(table: RestaurantTable) -> dict[str, Any]:
    return {
        "id": table.id,
        "table_number": table.table_number,
        "name": table.name,
        "capacity": table.capacity,
        "section": table.section,
        "camera_id": table.camera_id,
        "status": table.status.value,
        "people_count": table.people_count,
        "plate_count": table.plate_count,
        "food_present": table.food_present,
        "occupied_since": _iso(table.occupied_since),
        "last_detection_at": _iso(table.last_detection_at),
        "last_status_change": _iso(table.last_status_change),
    }


def serialize_task(task: CleaningTask) -> dict[str, Any]:
    return {
        "id": task.id,
        "table_id": task.table_id,
        "table_number": task.table.table_number if task.table else None,
        "assigned_to_id": task.assigned_to_id,
        "status": task.status.value,
        "notes": task.notes,
        "created_at": _iso(task.created_at),
        "started_at": _iso(task.started_at),
        "completed_at": _iso(task.completed_at),
    }


# --------------------------------------------------------------------------- #
# State machine
# --------------------------------------------------------------------------- #
def infer_status(people: int, plates: int, food: bool) -> TableStatus:
    """Derive the raw table status from object counts inside the table ROI.

    CLEAN is never inferred — only staff can confirm a table is ready again.
    """
    if people > 0:
        return TableStatus.OCCUPIED
    if plates > 0 or food:
        return TableStatus.DIRTY
    return TableStatus.EMPTY


def _handle_task_transition(
    db: Session,
    table: RestaurantTable,
    previous: TableStatus,
    current: TableStatus,
    now: datetime,
) -> list[CleaningTask]:
    """Create/close cleaning tasks that follow from a status change."""
    touched: list[CleaningTask] = []
    open_tasks = db.scalars(
        select(CleaningTask).where(
            CleaningTask.table_id == table.id,
            CleaningTask.status.in_(OPEN_TASK_STATES),
        )
    ).all()

    if current == TableStatus.DIRTY and previous != TableStatus.DIRTY and not open_tasks:
        task = CleaningTask(
            table_id=table.id,
            status=TaskStatus.PENDING,
            notes="Auto-requested by detections",
        )
        db.add(task)
        db.flush()
        touched.append(task)
    elif current == TableStatus.OCCUPIED:
        # A guest sat down before staff confirmed the clean-up; close stale tasks.
        for task in open_tasks:
            task.status = TaskStatus.COMPLETED
            task.completed_at = now
            task.notes = (task.notes or "") + " | auto-closed: table re-seated"
            touched.append(task)

    return touched


async def ingest_detections(
    db: Session,
    camera_id: int,
    detections: list[TableDetection],
    captured_at: datetime,
) -> list[dict[str, Any]]:
    camera = db.get(Camera, camera_id)
    if camera is None:
        raise LookupError(f"Camera {camera_id} not found")

    now = datetime.now(timezone.utc)
    results: list[dict[str, Any]] = []
    tables_touched: list[RestaurantTable] = []
    tasks_touched: list[CleaningTask] = []

    for detection in detections:
        table = db.scalar(
            select(RestaurantTable).where(
                RestaurantTable.table_number == detection.table_number
            )
        )
        if table is None:
            continue

        previous = table.status
        current = infer_status(detection.people, detection.plates, detection.food)

        table.people_count = detection.people
        table.plate_count = detection.plates
        table.food_present = detection.food
        table.last_detection_at = captured_at
        if table.camera_id is None:
            table.camera_id = camera_id

        if current == TableStatus.OCCUPIED and previous != TableStatus.OCCUPIED:
            table.occupied_since = captured_at
        elif current != TableStatus.OCCUPIED:
            table.occupied_since = None

        if current != previous:
            table.last_status_change = now

        table.status = current

        db.add(
            DetectionEvent(
                camera_id=camera_id,
                table_id=table.id,
                people_count=detection.people,
                plate_count=detection.plates,
                food_present=detection.food,
                reported_status=current,
                confidence=detection.confidence,
                raw=detection.model_dump(mode="json"),
                captured_at=captured_at,
            )
        )

        tasks_touched.extend(_handle_task_transition(db, table, previous, current, now))
        tables_touched.append(table)
        results.append(
            {
                "table_number": table.table_number,
                "table_id": table.id,
                "previous_status": previous.value,
                "status": current.value,
            }
        )

    db.commit()

    for table in tables_touched:
        await manager.broadcast({"type": "table_update", "table": serialize_table(table)})
    for task in tasks_touched:
        await manager.broadcast({"type": "task_update", "task": serialize_task(task)})

    return results
