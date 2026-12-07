from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import hash_password
from app.models import Camera, RestaurantTable, User, UserRole


def seed_database(db: Session) -> None:
    """Idempotently create demo data so a fresh checkout runs immediately."""
    if db.scalar(select(func.count()).select_from(User)) == 0:
        db.add_all(
            [
                User(
                    email=settings.seed_admin_email,
                    full_name="Hotel Admin",
                    hashed_password=hash_password(settings.seed_admin_password),
                    role=UserRole.ADMIN,
                ),
                User(
                    email=settings.seed_staff_email,
                    full_name="Floor Staff",
                    hashed_password=hash_password(settings.seed_staff_password),
                    role=UserRole.STAFF,
                ),
            ]
        )
        db.commit()

    camera = db.scalar(select(Camera).order_by(Camera.id))
    if camera is None:
        camera = Camera(name="Main Hall CCTV", location="Main Hall", source="0")
        db.add(camera)
        db.commit()
        db.refresh(camera)

    if db.scalar(select(func.count()).select_from(RestaurantTable)) == 0:
        tables = []
        for index in range(1, settings.seed_tables + 1):
            tables.append(
                RestaurantTable(
                    table_number=f"T-{index:02d}",
                    name=f"Table {index}",
                    capacity=4 if index % 3 else 6,
                    section="Main Hall",
                    camera_id=camera.id,
                )
            )
        db.add_all(tables)
        db.commit()
