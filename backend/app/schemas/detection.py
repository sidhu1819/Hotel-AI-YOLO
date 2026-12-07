from datetime import datetime, timezone

from pydantic import BaseModel, Field


class TableDetection(BaseModel):
    """Aggregated object counts for a single table ROI in one frame/batch."""

    table_number: str
    people: int = Field(default=0, ge=0)
    plates: int = Field(default=0, ge=0)
    food: bool = False
    confidence: float | None = Field(default=None, ge=0, le=1)


class DetectionBatch(BaseModel):
    camera_id: int
    captured_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    tables: list[TableDetection] = Field(default_factory=list)


class TableDetectionResult(BaseModel):
    table_number: str
    table_id: int
    previous_status: str
    status: str


class DetectionBatchResult(BaseModel):
    camera_id: int
    received: int
    updated: int
    results: list[TableDetectionResult]
