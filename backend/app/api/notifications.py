"""Notifications and alert management routes."""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from datetime import datetime
from app.core.database import get_db
from app.core.security import get_current_user, require_admin
from app.models.security import Notification, SecurityIncident
from app.models.user import User

router = APIRouter(prefix="/api/notifications", tags=["Notifications"])


@router.get("")
def list_notifications(
    limit: int = 50,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    q = db.query(Notification).filter(Notification.recipient_id == current_user.id)
    notifications = q.order_by(Notification.created_at.desc()).limit(limit).all()
    return [
        {
            "id": n.id,
            "incident_id": n.incident_id,
            "incident_ref": n.incident.incident_ref if n.incident else None,
            "severity": n.incident.severity if n.incident else None,
            "notification_type": n.notification_type,
            "status": n.status,
            "message": n.message,
            "sent_at": n.sent_at.isoformat() if n.sent_at else None,
            "acknowledged_at": n.acknowledged_at.isoformat() if n.acknowledged_at else None,
            "created_at": n.created_at.isoformat() if n.created_at else None,
            "is_simulated": bool(n.incident.is_simulated) if n.incident else False,
        }
        for n in notifications
    ]


@router.patch("/{notification_id}/acknowledge")
def acknowledge(
    notification_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    n = db.query(Notification).filter(
        Notification.id == notification_id,
        Notification.recipient_id == current_user.id
    ).first()
    if not n:
        raise HTTPException(404, "Notification not found")
    n.status = "acknowledged"
    n.acknowledged_at = datetime.utcnow()
    db.commit()
    return {"message": "Acknowledged"}


@router.get("/unread-count")
def unread_count(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    count = db.query(Notification).filter(
        Notification.recipient_id == current_user.id,
        Notification.status.in_(["sent", "delivered"]),
    ).count()
    return {"count": count}
