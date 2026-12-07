from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, require_detector
from app.db.session import get_db
from app.models import DetectionEvent, RestaurantTable, User
from app.schemas.detection import DetectionBatch, DetectionBatchResult, TableDetectionResult
from app.services.table_state import ingest_detections

router = APIRouter(prefix="/detections", tags=["detections"])


@router.post("/batch", response_model=DetectionBatchResult)
async def ingest_batch(
    payload: DetectionBatch,
    db: Session = Depends(get_db),
    _: None = Depends(require_detector),
) -> DetectionBatchResult:
    """Called by the YOLO detector service once per processed frame batch."""
    try:
        results = await ingest_detections(
            db, payload.camera_id, payload.tables, payload.captured_at
        )
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc

    return DetectionBatchResult(
        camera_id=payload.camera_id,
        received=len(payload.tables),
        updated=len(results),
        results=[TableDetectionResult(**result) for result in results],
    )


@router.get("/recent")
def recent_detections(
    limit: int = Query(default=50, ge=1, le=200),
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
) -> list[dict]:
    rows = db.execute(
        select(DetectionEvent, RestaurantTable.table_number)
        .outerjoin(RestaurantTable, DetectionEvent.table_id == RestaurantTable.id)
        .order_by(DetectionEvent.id.desc())
        .limit(limit)
    ).all()

    return [
        {
            "id": event.id,
            "camera_id": event.camera_id,
            "table_id": event.table_id,
            "table_number": table_number,
            "people_count": event.people_count,
            "plate_count": event.plate_count,
            "food_present": event.food_present,
            "reported_status": event.reported_status.value,
            "confidence": event.confidence,
            "captured_at": event.captured_at.isoformat(),
            "created_at": event.created_at.isoformat(),
        }
        for event, table_number in rows
    ]
