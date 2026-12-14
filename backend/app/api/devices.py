"""CCTV Device management routes."""
from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional, List
from app.core.database import get_db
from app.core.security import get_current_user, require_admin
from app.core.encryption import encrypt_credential
from app.models.device import CCTVDevice, CameraCapability
from app.models.user import User
from app.services.camera_service import run_connectivity_test

router = APIRouter(prefix="/api/devices", tags=["CCTV Devices"])


class DeviceCreate(BaseModel):
    camera_name: str
    manufacturer: Optional[str] = None
    model: Optional[str] = None
    ip_address: str
    port: int = 80
    installation_location: Optional[str] = None
    camera_type: str = "dome"
    connection_type: str = "wired"
    onvif_username: Optional[str] = None
    onvif_password: Optional[str] = None
    rtsp_url: Optional[str] = None
    monitoring_status: str = "active"
    notes: Optional[str] = None


class DeviceUpdate(BaseModel):
    camera_name: Optional[str] = None
    manufacturer: Optional[str] = None
    model: Optional[str] = None
    ip_address: Optional[str] = None
    port: Optional[int] = None
    installation_location: Optional[str] = None
    camera_type: Optional[str] = None
    connection_type: Optional[str] = None
    onvif_username: Optional[str] = None
    onvif_password: Optional[str] = None
    rtsp_url: Optional[str] = None
    monitoring_status: Optional[str] = None
    notes: Optional[str] = None


def device_to_dict(d: CCTVDevice) -> dict:
    return {
        "id": d.id,
        "owner_id": d.owner_id,
        "camera_name": d.camera_name,
        "manufacturer": d.manufacturer,
        "model": d.model,
        "ip_address": d.ip_address,
        "port": d.port,
        "installation_location": d.installation_location,
        "camera_type": d.camera_type,
        "connection_type": d.connection_type,
        "onvif_username": d.onvif_username,
        "rtsp_url": d.rtsp_url,
        "monitoring_status": d.monitoring_status,
        "connection_status": d.connection_status,
        "last_seen": d.last_seen.isoformat() if d.last_seen else None,
        "supports_onvif": bool(d.supports_onvif),
        "supports_rtsp": bool(d.supports_rtsp),
        "supports_https": bool(d.supports_https),
        "firmware_version": d.firmware_version,
        "serial_number": d.serial_number,
        "notes": d.notes,
        "created_at": d.created_at.isoformat() if d.created_at else None,
        "capabilities": {
            "ptz": bool(d.capabilities.ptz),
            "two_way_audio": bool(d.capabilities.two_way_audio),
            "motion_detection": bool(d.capabilities.motion_detection),
            "night_vision": bool(d.capabilities.night_vision),
            "onvif_events": bool(d.capabilities.onvif_events),
        } if d.capabilities else None,
    }


@router.post("")
def add_device(req: DeviceCreate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    device = CCTVDevice(
        owner_id=current_user.id,
        camera_name=req.camera_name,
        manufacturer=req.manufacturer,
        model=req.model,
        ip_address=req.ip_address,
        port=req.port,
        installation_location=req.installation_location,
        camera_type=req.camera_type,
        connection_type=req.connection_type,
        onvif_username=req.onvif_username,
        onvif_password_enc=encrypt_credential(req.onvif_password) if req.onvif_password else None,
        rtsp_url=req.rtsp_url,
        monitoring_status=req.monitoring_status,
        connection_status="unknown",
        notes=req.notes,
    )
    db.add(device)
    db.flush()
    cap = CameraCapability(device_id=device.id)
    db.add(cap)
    db.commit()
    db.refresh(device)
    return device_to_dict(device)


@router.get("")
def list_devices(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    if current_user.role == "central_authority_admin":
        devices = db.query(CCTVDevice).all()
    else:
        devices = db.query(CCTVDevice).filter(CCTVDevice.owner_id == current_user.id).all()
    return [device_to_dict(d) for d in devices]


@router.get("/{device_id}")
def get_device(device_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    device = db.query(CCTVDevice).filter(CCTVDevice.id == device_id).first()
    if not device:
        raise HTTPException(404, "Device not found")
    if current_user.role != "central_authority_admin" and device.owner_id != current_user.id:
        raise HTTPException(403, "Access denied")
    return device_to_dict(device)


@router.put("/{device_id}")
def update_device(device_id: int, req: DeviceUpdate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    device = db.query(CCTVDevice).filter(CCTVDevice.id == device_id).first()
    if not device:
        raise HTTPException(404, "Device not found")
    if current_user.role != "central_authority_admin" and device.owner_id != current_user.id:
        raise HTTPException(403, "Access denied")
    for field, value in req.dict(exclude_unset=True).items():
        if field == "onvif_password" and value:
            device.onvif_password_enc = encrypt_credential(value)
        elif field != "onvif_password":
            setattr(device, field, value)
    db.commit()
    db.refresh(device)
    return device_to_dict(device)


@router.delete("/{device_id}")
def delete_device(device_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    device = db.query(CCTVDevice).filter(CCTVDevice.id == device_id).first()
    if not device:
        raise HTTPException(404, "Device not found")
    if current_user.role != "central_authority_admin" and device.owner_id != current_user.id:
        raise HTTPException(403, "Access denied")
    db.delete(device)
    db.commit()
    return {"message": "Device deleted"}


@router.post("/{device_id}/test-connection")
def test_connection(device_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    device = db.query(CCTVDevice).filter(CCTVDevice.id == device_id).first()
    if not device:
        raise HTTPException(404, "Device not found")
    if current_user.role != "central_authority_admin" and device.owner_id != current_user.id:
        raise HTTPException(403, "Access denied")
    result = run_connectivity_test(device_id, db)
    return result
