from fastapi import APIRouter, Depends, Query, WebSocket, WebSocketDisconnect
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.security import decode_token
from app.db.session import get_db
from app.models import RestaurantTable, User
from app.services.realtime import manager
from app.services.table_state import serialize_table

router = APIRouter(tags=["realtime"])


@router.websocket("/ws/tables")
async def tables_socket(
    websocket: WebSocket, token: str = Query(default=""), db: Session = Depends(get_db)
) -> None:
    payload = decode_token(token)
    if payload is None:
        await websocket.close(code=1008)  # policy violation
        return

    user = db.get(User, int(payload.get("sub", 0)))
    if user is None or not user.is_active:
        await websocket.close(code=1008)
        return

    await manager.connect(websocket)
    try:
        tables = db.scalars(
            select(RestaurantTable).order_by(RestaurantTable.table_number)
        ).all()
        await websocket.send_json(
            {"type": "snapshot", "tables": [serialize_table(t) for t in tables]}
        )
        # Clients don't need to send anything; reading keeps the socket alive and
        # surfaces disconnects so the connection is cleaned up.
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        pass
    finally:
        await manager.disconnect(websocket)
