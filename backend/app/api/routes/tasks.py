from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import or_, select
from sqlalchemy.orm import Session, joinedload

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models import CleaningTask, RestaurantTable, TableStatus, TaskStatus, User, UserRole
from app.schemas.task import TaskRead, TaskUpdate
from app.services.realtime import manager
from app.services.table_state import OPEN_TASK_STATES, serialize_table, serialize_task

router = APIRouter(prefix="/tasks", tags=["tasks"])


def _to_read(task: CleaningTask) -> TaskRead:
    return TaskRead.model_validate(task).model_copy(
        update={"table_number": task.table.table_number if task.table else None}
    )


@router.get("", response_model=list[TaskRead])
def list_tasks(
    only_open: bool = Query(default=True),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> list[TaskRead]:
    stmt = select(CleaningTask).options(joinedload(CleaningTask.table))
    if only_open:
        stmt = stmt.where(CleaningTask.status.in_(OPEN_TASK_STATES))
    if user.role == UserRole.STAFF:
        # Staff see unassigned work plus anything assigned to them.
        stmt = stmt.where(
            or_(CleaningTask.assigned_to_id.is_(None), CleaningTask.assigned_to_id == user.id)
        )
    tasks = db.scalars(stmt.order_by(CleaningTask.created_at)).all()
    return [_to_read(task) for task in tasks]


@router.patch("/{task_id}", response_model=TaskRead)
async def update_task(
    task_id: int,
    payload: TaskUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> TaskRead:
    task = db.get(CleaningTask, task_id)
    if task is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found")

    if (
        user.role == UserRole.STAFF
        and task.assigned_to_id is not None
        and task.assigned_to_id != user.id
    ):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, detail="Task is assigned to someone else"
        )

    now = datetime.now(timezone.utc)
    task.status = payload.status
    if payload.notes is not None:
        task.notes = payload.notes

    if payload.status == TaskStatus.IN_PROGRESS:
        task.assigned_to_id = task.assigned_to_id or user.id
        task.started_at = task.started_at or now
    elif payload.status in (TaskStatus.COMPLETED, TaskStatus.CANCELLED):
        task.assigned_to_id = task.assigned_to_id or user.id
        task.completed_at = now

    table: RestaurantTable | None = None
    if payload.status == TaskStatus.COMPLETED:
        table = db.get(RestaurantTable, task.table_id)
        if table is not None:
            table.status = TableStatus.CLEAN
            table.people_count = 0
            table.plate_count = 0
            table.food_present = False
            table.occupied_since = None
            table.last_status_change = now

    db.commit()
    db.refresh(task)

    await manager.broadcast({"type": "task_update", "task": serialize_task(task)})
    if table is not None:
        await manager.broadcast({"type": "table_update", "table": serialize_table(table)})

    return _to_read(task)
