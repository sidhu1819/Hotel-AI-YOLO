from __future__ import annotations

from datetime import datetime

from sqlalchemy import JSON, Boolean, DateTime, Enum, Float, ForeignKey, Integer, func
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base
from app.models.enums import TableStatus


class DetectionEvent(Base):
    __tablename__ = "detection_events"

    id: Mapped[int] = mapped_column(primary_key=True)
    camera_id: Mapped[int] = mapped_column(
        ForeignKey("cameras.id", ondelete="CASCADE"), index=True
    )
    table_id: Mapped[int | None] = mapped_column(
        ForeignKey("restaurant_tables.id", ondelete="SET NULL"), nullable=True, index=True
    )

    people_count: Mapped[int] = mapped_column(Integer, default=0)
    plate_count: Mapped[int] = mapped_column(Integer, default=0)
    food_present: Mapped[bool] = mapped_column(Boolean, default=False)
    reported_status: Mapped[TableStatus] = mapped_column(
        Enum(TableStatus, name="table_status", values_callable=lambda e: [m.value for m in e])
    )
    confidence: Mapped[float | None] = mapped_column(Float, nullable=True)
    raw: Mapped[dict | None] = mapped_column(JSON, nullable=True)

    captured_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), index=True
    )
