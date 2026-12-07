from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models import Camera, CleaningTask, RestaurantTable, TableStatus, TaskStatus, User
from app.schemas.dashboard import DashboardSummary

router = APIRouter(prefix="/dashboard", tags=["dashboard"])


@router.get("/summary", response_model=DashboardSummary)
def summary(
    db: Session = Depends(get_db), _: User = Depends(get_current_user)
) -> DashboardSummary:
    counts = dict(
        db.execute(
            select(RestaurantTable.status, func.count()).group_by(RestaurantTable.status)
        ).all()
    )

    return DashboardSummary(
        total_tables=sum(counts.values()),
        occupied=counts.get(TableStatus.OCCUPIED, 0),
        empty=counts.get(TableStatus.EMPTY, 0),
        dirty=counts.get(TableStatus.DIRTY, 0),
        clean=counts.get(TableStatus.CLEAN, 0),
        active_cameras=db.scalar(
            select(func.count()).select_from(Camera).where(Camera.is_active.is_(True))
        )
        or 0,
        pending_tasks=db.scalar(
            select(func.count())
            .select_from(CleaningTask)
            .where(CleaningTask.status.in_((TaskStatus.PENDING, TaskStatus.IN_PROGRESS)))
        )
        or 0,
    )
