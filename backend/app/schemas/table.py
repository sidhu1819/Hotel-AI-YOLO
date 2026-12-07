from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.models.enums import TableStatus


class TableBase(BaseModel):
    table_number: str = Field(min_length=1, max_length=20)
    name: str = Field(min_length=1, max_length=120)
    capacity: int = Field(default=4, ge=1, le=50)
    section: str | None = None
    camera_id: int | None = None


class TableCreate(TableBase):
    pass


class TableUpdate(BaseModel):
    name: str | None = None
    capacity: int | None = Field(default=None, ge=1, le=50)
    section: str | None = None
    camera_id: int | None = None


class TableRead(TableBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    status: TableStatus
    people_count: int
    plate_count: int
    food_present: bool
    occupied_since: datetime | None
    last_detection_at: datetime | None
    last_status_change: datetime
