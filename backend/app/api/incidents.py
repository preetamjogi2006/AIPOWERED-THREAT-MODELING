"""Security incidents and intrusion detection routes."""
from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime
from app.core.database import get_db
from app.core.security import get_current_user, require_admin
from app.models.security import SecurityIncident, SecurityEvent, DetectionRule, Notification
from app.models.user import User
from app.detection.engine import run_detection_engine, generate_incident_ref
from app.services.notification_service import dispatch_incident_alerts

router = APIRouter(prefix="/api/incidents", tags=["Incidents"])


def incident_to_dict(inc: SecurityIncident) -> dict:
    device = inc.device
    return {
        "id": inc.id,
        "incident_ref": inc.incident_ref,
        "device_id": inc.device_id,
        "camera_name": device.camera_name if device else None,
        "camera_ip": device.ip_address if device else None,
        "source_ip": inc.source_ip,
        "event_category": inc.event_category,
        "detection_method": inc.detection_method,
        "severity": inc.severity,
        "confidence": inc.confidence,
        "status": inc.status,
        "description": inc.description,
        "recommended_action": inc.recommended_action,
        "is_simulated": bool(inc.is_simulated),
        "detected_at": inc.detected_at.isoformat() if inc.detected_at else None,
        "resolved_at": inc.resolved_at.isoformat() if inc.resolved_at else None,
        "evidence_count": len(inc.evidence) if inc.evidence else 0,
        "has_ai_analysis": inc.ai_analysis is not None,
    }


@router.get("")
def list_incidents(
    severity: Optional[str] = None,
    status: Optional[str] = None,
    limit: int = 50,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    q = db.query(SecurityIncident)
    if current_user.role != "central_authority_admin":
        from app.models.device import CCTVDevice
        owned_device_ids = [d.id for d in db.query(CCTVDevice).filter(CCTVDevice.owner_id == current_user.id).all()]
        q = q.filter(SecurityIncident.device_id.in_(owned_device_ids))
    if severity:
        q = q.filter(SecurityIncident.severity == severity)
    if status:
        q = q.filter(SecurityIncident.status == status)
    incidents = q.order_by(SecurityIncident.detected_at.desc()).limit(limit).all()
    return [incident_to_dict(i) for i in incidents]


@router.get("/{incident_id}")
def get_incident(incident_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    inc = db.query(SecurityIncident).filter(SecurityIncident.id == incident_id).first()
    if not inc:
        raise HTTPException(404, "Incident not found")
    data = incident_to_dict(inc)
    data["evidence"] = [
        {"type": e.evidence_type, "description": e.description, "created_at": e.created_at.isoformat() if e.created_at else None}
        for e in inc.evidence
    ]
    return data


@router.patch("/{incident_id}/status")
def update_status(
    incident_id: int,
    body: dict,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    inc = db.query(SecurityIncident).filter(SecurityIncident.id == incident_id).first()
    if not inc:
        raise HTTPException(404, "Incident not found")
    new_status = body.get("status")
    if new_status not in ("open", "investigating", "resolved", "false_positive"):
        raise HTTPException(400, "Invalid status")
    inc.status = new_status
    if new_status == "resolved":
        inc.resolved_at = datetime.utcnow()
    db.commit()
    return {"message": "Status updated", "status": new_status}


@router.post("/simulate")
async def simulate_incident(
    body: dict,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Demonstration mode: generate a clearly labelled simulated security event
    and run the actual detection engine against it.
    """
    device_id = body.get("device_id")
    event_type = body.get("event_type", "failed_login")
    source_ip = body.get("source_ip", "192.168.99.100")
    count = int(body.get("count", 6))

    valid_sim_types = (
        "failed_login", "rtsp_attempt", "auth_failure", "unknown_ip_access",
        "port_scan", "config_tampering", "untraced_access", "stream_exposure",
        "privilege_escalation",
    )
    if event_type not in valid_sim_types:
        raise HTTPException(400, "Invalid event_type for simulation")

    # Insert simulated events
    created_events = []
    for _ in range(count):
        ev = SecurityEvent(
            device_id=device_id,
            source_ip=source_ip,
            event_type=event_type,
            protocol="TCP",
            is_simulated=1,
            processed=0,
            raw_data={"simulation": True, "source_ip": source_ip},
        )
        db.add(ev)
        db.flush()
        created_events.append(ev)
    db.commit()

    # Run detection engine on the last event
    incident = None
    for ev in created_events:
        db.refresh(ev)
        result = run_detection_engine(db, ev)
        if result:
            incident = result
            break

    if incident:
        from app.services.stride_service import generate_stride_threats_for_incident
        await generate_stride_threats_for_incident(incident.id, db)
        await dispatch_incident_alerts(incident, db)
        return {
            "message": "Simulation complete — incident detected & STRIDE threat classified",
            "incident_ref": incident.incident_ref,
            "incident_id": incident.id,
            "severity": incident.severity,
        }

    return {
        "message": f"Simulation complete — {count} events injected, threshold not yet reached. Add more events to trigger an incident.",
        "events_created": count,
    }


@router.get("/rules/list")
def list_rules(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    rules = db.query(DetectionRule).all()
    return [
        {
            "id": r.id,
            "rule_name": r.rule_name,
            "description": r.description,
            "event_type": r.event_type,
            "threshold": r.threshold,
            "time_window_seconds": r.time_window_seconds,
            "severity": r.severity,
            "is_active": bool(r.is_active),
        }
        for r in rules
    ]
