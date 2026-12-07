from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, require_admin
from app.db.session import get_db
from app.models import CleaningTask, RestaurantTable, TableStatus, TaskStatus, User
from app.schemas.table import TableCreate, TableRead, TableUpdate
from app.schemas.task import TaskRead
from app.services.realtime import manager
from app.services.table_state import OPEN_TASK_STATES, serialize_table, serialize_task

router = APIRouter(prefix="/tables", tags=["tables"])


def _get_table(db: Session, table_id: int) -> RestaurantTable:
    table = db.get(RestaurantTable, table_id)
    if table is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Table not found")
    return table


@router.get("", response_model=list[TableRead])
def list_tables(
    status_filter: TableStatus | None = Query(default=None, alias="status"),
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
) -> list[RestaurantTable]:
    stmt = select(RestaurantTable).order_by(RestaurantTable.table_number)
    if status_filter is not None:
        stmt = stmt.where(RestaurantTable.status == status_filter)
    return list(db.scalars(stmt).all())


@router.post("", response_model=TableRead, status_code=status.HTTP_201_CREATED)
def create_table(
    payload: TableCreate,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
) -> RestaurantTable:
    exists = db.scalar(
        select(RestaurantTable).where(RestaurantTable.table_number == payload.table_number)
    )
    if exists is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail="Table number already exists"
        )
    table = RestaurantTable(**payload.model_dump())
    db.add(table)
    db.commit()
    db.refresh(table)
    return table


@router.patch("/{table_id}", response_model=TableRead)
def update_table(
    table_id: int,
    payload: TableUpdate,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
) -> RestaurantTable:
    table = _get_table(db, table_id)
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(table, field, value)
    db.commit()
    db.refresh(table)
    return table


@router.post("/{table_id}/clean", response_model=TableRead)
async def mark_cleaned(
    table_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> RestaurantTable:
    """Staff confirms the table is clean and ready for the next guest."""
    table = _get_table(db, table_id)
    now = datetime.now(timezone.utc)

    table.status = TableStatus.CLEAN
    table.last_status_change = now
    table.people_count = 0
    table.plate_count = 0
    table.food_present = False
    table.occupied_since = None

    open_tasks = db.scalars(
        select(CleaningTask).where(
            CleaningTask.table_id == table.id,
            CleaningTask.status.in_(OPEN_TASK_STATES),
        )
    ).all()
    for task in open_tasks:
        task.status = TaskStatus.COMPLETED
        task.completed_at = now
        task.assigned_to_id = task.assigned_to_id or user.id

    db.commit()

    await manager.broadcast({"type": "table_update", "table": serialize_table(table)})
    for task in open_tasks:
        await manager.broadcast({"type": "task_update", "task": serialize_task(task)})
    return table


@router.post("/{table_id}/request-cleaning", response_model=TaskRead)
async def request_cleaning(
    table_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> TaskRead:
    """Manually flag a table as dirty and queue a cleaning task."""
    table = _get_table(db, table_id)

    task = db.scalar(
        select(CleaningTask).where(
            CleaningTask.table_id == table.id,
            CleaningTask.status.in_(OPEN_TASK_STATES),
        )
    )
    if task is None:
        task = CleaningTask(
            table_id=table.id,
            status=TaskStatus.PENDING,
            notes=f"Requested by {user.full_name}",
        )
        db.add(task)

    if table.status in (TableStatus.CLEAN, TableStatus.EMPTY):
        table.status = TableStatus.DIRTY
        table.last_status_change = datetime.now(timezone.utc)

    db.commit()
    db.refresh(task)

    await manager.broadcast({"type": "table_update", "table": serialize_table(table)})
    await manager.broadcast({"type": "task_update", "task": serialize_task(task)})

    payload = TaskRead.model_validate(task)
    return payload.model_copy(update={"table_number": table.table_number})
