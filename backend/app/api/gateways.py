"""
Monitoring Gateway routes.
Gateways authenticate with API keys and send heartbeats + events.
"""
import hashlib
import secrets
from fastapi import APIRouter, Depends, HTTPException, Header
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime
from app.core.database import get_db
from app.core.security import get_current_user, require_admin
from app.models.device import MonitoringGateway
from app.models.security import SecurityEvent
from app.models.user import User
from app.detection.engine import run_detection_engine
from app.services.notification_service import dispatch_incident_alerts
import asyncio

router = APIRouter(prefix="/api/gateways", tags=["Monitoring Gateways"])


def hash_api_key(key: str) -> str:
    return hashlib.sha256(key.encode()).hexdigest()


class GatewayCreate(BaseModel):
    gateway_name: str
    description: Optional[str] = None
    connection_type: str = "mirror_port"
    ip_address: Optional[str] = None


class GatewayEvent(BaseModel):
    source_ip: Optional[str] = None
    destination_ip: Optional[str] = None
    event_type: str
    protocol: Optional[str] = None
    port: Optional[int] = None
    raw_data: Optional[dict] = None
    event_time: Optional[str] = None
    is_simulated: bool = False
    device_ip: Optional[str] = None  # match to registered device


class GatewayEventBatch(BaseModel):
    events: List[GatewayEvent]


def _get_gateway_by_key(api_key: str, db: Session) -> MonitoringGateway:
    key_hash = hash_api_key(api_key)
    gw = db.query(MonitoringGateway).filter(MonitoringGateway.api_key_hash == key_hash).first()
    if not gw:
        raise HTTPException(401, "Invalid gateway API key")
    return gw


@router.post("")
def register_gateway(
    req: GatewayCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    raw_key = secrets.token_hex(32)
    gw = MonitoringGateway(
        gateway_name=req.gateway_name,
        api_key_hash=hash_api_key(raw_key),
        owner_id=current_user.id,
        description=req.description,
        connection_type=req.connection_type,
        ip_address=req.ip_address,
        status="inactive",
    )
    db.add(gw)
    db.commit()
    db.refresh(gw)
    return {
        "id": gw.id,
        "gateway_name": gw.gateway_name,
        "api_key": raw_key,  # Only shown ONCE at registration
        "message": "Save this API key — it will not be shown again.",
    }


@router.get("")
def list_gateways(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    if current_user.role == "central_authority_admin":
        gateways = db.query(MonitoringGateway).all()
    else:
        gateways = db.query(MonitoringGateway).filter(MonitoringGateway.owner_id == current_user.id).all()
    return [
        {
            "id": g.id,
            "gateway_name": g.gateway_name,
            "description": g.description,
            "connection_type": g.connection_type,
            "ip_address": g.ip_address,
            "status": g.status,
            "last_heartbeat": g.last_heartbeat.isoformat() if g.last_heartbeat else None,
            "last_event_time": g.last_event_time.isoformat() if g.last_event_time else None,
            "version": g.version,
            "created_at": g.created_at.isoformat() if g.created_at else None,
        }
        for g in gateways
    ]


@router.delete("/{gateway_id}")
def delete_gateway(gateway_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    gw = db.query(MonitoringGateway).filter(MonitoringGateway.id == gateway_id).first()
    if not gw:
        raise HTTPException(404, "Gateway not found")
    if current_user.role != "central_authority_admin" and gw.owner_id != current_user.id:
        raise HTTPException(403, "Access denied")
    db.delete(gw)
    db.commit()
    return {"message": "Gateway deleted"}


# --- Gateway-authenticated endpoints ---

@router.post("/heartbeat")
def heartbeat(
    version: Optional[str] = None,
    x_gateway_key: str = Header(...),
    db: Session = Depends(get_db)
):
    gw = _get_gateway_by_key(x_gateway_key, db)
    gw.status = "active"
    gw.last_heartbeat = datetime.utcnow()
    if version:
        gw.version = version
    db.commit()
    return {"status": "ok", "gateway_id": gw.id, "server_time": datetime.utcnow().isoformat()}


@router.post("/events")
async def receive_events(
    batch: GatewayEventBatch,
    x_gateway_key: str = Header(...),
    db: Session = Depends(get_db)
):
    gw = _get_gateway_by_key(x_gateway_key, db)
    gw.last_event_time = datetime.utcnow()
    gw.status = "active"

    created_incidents = []
    for ev_data in batch.events:
        # Try to match device by IP
        device_id = None
        if ev_data.device_ip:
            from app.models.device import CCTVDevice
            dev = db.query(CCTVDevice).filter(CCTVDevice.ip_address == ev_data.device_ip).first()
            if dev:
                device_id = dev.id

        ev = SecurityEvent(
            device_id=device_id,
            gateway_id=gw.id,
            source_ip=ev_data.source_ip,
            destination_ip=ev_data.destination_ip,
            event_type=ev_data.event_type,
            protocol=ev_data.protocol,
            port=ev_data.port,
            raw_data=ev_data.raw_data or {},
            is_simulated=1 if ev_data.is_simulated else 0,
        )
        if ev_data.event_time:
            try:
                ev.event_time = datetime.fromisoformat(ev_data.event_time)
            except Exception:
                pass
        db.add(ev)
        db.flush()

        incident = run_detection_engine(db, ev)
        if incident:
            created_incidents.append(incident)

    db.commit()

    # Send alerts for new incidents
    for incident in created_incidents:
        await dispatch_incident_alerts(incident, db)

    return {
        "received": len(batch.events),
        "incidents_created": len(created_incidents),
        "incident_refs": [i.incident_ref for i in created_incidents],
    }
