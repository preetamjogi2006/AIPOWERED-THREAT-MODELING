"""WebSocket endpoint and dashboard stats."""
from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Depends, Query
from sqlalchemy.orm import Session
from sqlalchemy import func
from app.core.database import get_db
from app.core.security import decode_token
from app.core.websocket_manager import manager
from app.models.security import SecurityIncident, SecurityEvent, Notification
from app.models.device import CCTVDevice
from app.models.user import User

router = APIRouter(tags=["WebSocket & Dashboard"])


@router.websocket("/ws/{user_id}")
async def websocket_endpoint(websocket: WebSocket, user_id: int, token: str = Query(...)):
    # Validate token
    try:
        payload = decode_token(token)
        token_user_id = int(payload.get("sub", 0))
        if token_user_id != user_id:
            await websocket.close(code=4003)
            return
    except Exception:
        await websocket.close(code=4001)
        return

    await manager.connect(websocket, user_id)
    try:
        while True:
            data = await websocket.receive_text()
            # Handle ping/pong keepalive
            if data == "ping":
                await websocket.send_text("pong")
    except WebSocketDisconnect:
        manager.disconnect(websocket, user_id)


@router.get("/api/dashboard/stats")
def dashboard_stats(db: Session = Depends(get_db)):
    total_cameras = db.query(func.count(CCTVDevice.id)).scalar()
    online_cameras = db.query(func.count(CCTVDevice.id)).filter(CCTVDevice.connection_status == "online").scalar()
    open_incidents = db.query(func.count(SecurityIncident.id)).filter(SecurityIncident.status == "open").scalar()
    critical_incidents = db.query(func.count(SecurityIncident.id)).filter(
        SecurityIncident.severity == "critical", SecurityIncident.status == "open"
    ).scalar()
    total_incidents = db.query(func.count(SecurityIncident.id)).scalar()
    unread_notifications = db.query(func.count(Notification.id)).filter(
        Notification.status.in_(["sent", "delivered"])
    ).scalar()

    # Recent incidents
    recent = db.query(SecurityIncident).order_by(SecurityIncident.detected_at.desc()).limit(5).all()

    return {
        "total_cameras": total_cameras,
        "online_cameras": online_cameras,
        "offline_cameras": total_cameras - online_cameras,
        "open_incidents": open_incidents,
        "critical_incidents": critical_incidents,
        "total_incidents": total_incidents,
        "unread_notifications": unread_notifications,
        "recent_incidents": [
            {
                "id": i.id,
                "incident_ref": i.incident_ref,
                "event_category": i.event_category,
                "severity": i.severity,
                "status": i.status,
                "detected_at": i.detected_at.isoformat() if i.detected_at else None,
                "is_simulated": bool(i.is_simulated),
            }
            for i in recent
        ],
    }
