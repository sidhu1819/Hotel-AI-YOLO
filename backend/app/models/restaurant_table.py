from __future__ import annotations

from datetime import datetime, timezone
from typing import TYPE_CHECKING

from sqlalchemy import Boolean, DateTime, Enum, ForeignKey, Integer, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.models.enums import TableStatus

if TYPE_CHECKING:
    from app.models.camera import Camera
    from app.models.cleaning_task import CleaningTask


class RestaurantTable(Base):
    __tablename__ = "restaurant_tables"

    id: Mapped[int] = mapped_column(primary_key=True)
    # Join key used by the detector config (e.g. "T-01").
    table_number: Mapped[str] = mapped_column(String(20), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(120))
    capacity: Mapped[int] = mapped_column(Integer, default=4)
    section: Mapped[str | None] = mapped_column(String(80), nullable=True)

    camera_id: Mapped[int | None] = mapped_column(
        ForeignKey("cameras.id", ondelete="SET NULL"), nullable=True
    )

    status: Mapped[TableStatus] = mapped_column(
        Enum(TableStatus, name="table_status", values_callable=lambda e: [m.value for m in e]),
        default=TableStatus.EMPTY,
        index=True,
    )
    people_count: Mapped[int] = mapped_column(Integer, default=0)
    plate_count: Mapped[int] = mapped_column(Integer, default=0)
    food_present: Mapped[bool] = mapped_column(Boolean, default=False)

    occupied_since: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    last_detection_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    last_status_change: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        server_default=func.now(),
    )

    camera: Mapped["Camera | None"] = relationship(back_populates="tables")
    tasks: Mapped[list["CleaningTask"]] = relationship(
        back_populates="table", cascade="all, delete-orphan"
    )
