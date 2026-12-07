from datetime import datetime

from pydantic import BaseModel, ConfigDict

from app.models.enums import TaskStatus


class TaskRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    table_id: int
    table_number: str | None = None
    assigned_to_id: int | None
    status: TaskStatus
    notes: str | None
    created_at: datetime
    started_at: datetime | None
    completed_at: datetime | None


class TaskUpdate(BaseModel):
    status: TaskStatus
    notes: str | None = None
