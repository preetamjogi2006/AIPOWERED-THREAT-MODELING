"""
Direct CCTV Connection Service (ONVIF + RTSP + HTTP checks).
"""
import socket
import logging
import requests
from datetime import datetime
from typing import Optional, Dict, Any
from sqlalchemy.orm import Session
from app.models.device import CCTVDevice, CameraCapability
from app.core.encryption import decrypt_credential

logger = logging.getLogger(__name__)

CONNECT_TIMEOUT = 5  # seconds


def test_tcp_port(ip: str, port: int, timeout: int = CONNECT_TIMEOUT) -> bool:
    """Test if a TCP port is reachable."""
    try:
        with socket.create_connection((ip, port), timeout=timeout):
            return True
    except (socket.timeout, ConnectionRefusedError, OSError):
        return False


def test_http_service(ip: str, port: int = 80, https: bool = False) -> dict:
    """Test HTTP/HTTPS service availability."""
    scheme = "https" if https else "http"
    url = f"{scheme}://{ip}:{port}/"
    try:
        r = requests.get(url, timeout=CONNECT_TIMEOUT, verify=False, allow_redirects=True)
        return {"available": True, "status_code": r.status_code, "url": url}
    except Exception as e:
        return {"available": False, "error": str(e), "url": url}


def test_rtsp_service(ip: str, port: int = 554) -> bool:
    """Test RTSP port availability."""
    return test_tcp_port(ip, port)


def test_onvif_connection(device: CCTVDevice) -> Dict[str, Any]:
    """
    Attempt ONVIF device management connection.
    Returns capability dict or error info.
    """
    result = {
        "success": False,
        "manufacturer": None,
        "model": None,
        "firmware": None,
        "serial": None,
        "capabilities": {},
        "error": None,
    }

    try:
        from onvif import ONVIFCamera
        password = decrypt_credential(device.onvif_password_enc) if device.onvif_password_enc else ""
        cam = ONVIFCamera(
            device.ip_address,
            device.port or 80,
            device.onvif_username or "",
            password,
            no_cache=True,
        )
        device_info = cam.devicemgmt.GetDeviceInformation()
        result["success"] = True
        result["manufacturer"] = str(device_info.Manufacturer or "")
        result["model"] = str(device_info.Model or "")
        result["firmware"] = str(device_info.FirmwareVersion or "")
        result["serial"] = str(device_info.SerialNumber or "")

        # Try capabilities
        try:
            caps = cam.devicemgmt.GetCapabilities()
            result["capabilities"]["has_ptz"] = caps.PTZ is not None
            result["capabilities"]["has_events"] = caps.Events is not None
            result["capabilities"]["has_imaging"] = caps.Imaging is not None
            result["capabilities"]["has_media"] = caps.Media is not None
        except Exception:
            pass

    except Exception as e:
        result["error"] = str(e)
        logger.warning(f"ONVIF connection failed for {device.ip_address}: {e}")

    return result


def run_connectivity_test(device_id: int, db: Session) -> Dict[str, Any]:
    """
    Full connectivity test: TCP ports, HTTP, HTTPS, RTSP, ONVIF.
    Updates device connection_status in DB.
    """
    device = db.query(CCTVDevice).filter(CCTVDevice.id == device_id).first()
    if not device:
        return {"error": "Device not found"}

    ip = device.ip_address
    report = {
        "device_id": device_id,
        "ip_address": ip,
        "tested_at": datetime.utcnow().isoformat(),
        "tcp_80": False,
        "tcp_443": False,
        "tcp_554": False,
        "tcp_8000": False,
        "http": {},
        "https": {},
        "rtsp": False,
        "onvif": {},
        "overall_status": "offline",
    }

    # Basic TCP checks
    report["tcp_80"] = test_tcp_port(ip, 80)
    report["tcp_443"] = test_tcp_port(ip, 443)
    report["tcp_554"] = test_tcp_port(ip, 554)
    report["tcp_8000"] = test_tcp_port(ip, 8000)

    # HTTP/HTTPS checks
    if report["tcp_80"]:
        report["http"] = test_http_service(ip, 80, https=False)
    if report["tcp_443"]:
        report["https"] = test_http_service(ip, 443, https=True)

    # RTSP check
    rtsp_port = 554
    report["rtsp"] = test_rtsp_service(ip, rtsp_port)

    # ONVIF check
    if device.onvif_username:
        report["onvif"] = test_onvif_connection(device)
    else:
        report["onvif"] = {"skipped": True, "reason": "No ONVIF credentials configured"}

    # Determine overall status
    any_port_open = any([report["tcp_80"], report["tcp_443"], report["tcp_554"], report["tcp_8000"]])
    report["overall_status"] = "online" if any_port_open else "offline"

    # Update device in DB
    device.connection_status = report["overall_status"]
    device.supports_rtsp = 1 if report["rtsp"] else 0
    device.supports_https = 1 if report["tcp_443"] else 0
    device.supports_onvif = 1 if report.get("onvif", {}).get("success") else 0
    device.last_seen = datetime.utcnow() if any_port_open else device.last_seen

    onvif_data = report.get("onvif", {})
    if onvif_data.get("success"):
        if onvif_data.get("manufacturer"):
            device.manufacturer = onvif_data["manufacturer"]
        if onvif_data.get("model"):
            device.model = onvif_data["model"]
        if onvif_data.get("firmware"):
            device.firmware_version = onvif_data["firmware"]
        if onvif_data.get("serial"):
            device.serial_number = onvif_data["serial"]

        # Update capabilities
        caps_data = onvif_data.get("capabilities", {})
        cap = db.query(CameraCapability).filter(CameraCapability.device_id == device_id).first()
        if not cap:
            cap = CameraCapability(device_id=device_id)
            db.add(cap)
        cap.ptz = 1 if caps_data.get("has_ptz") else 0
        cap.onvif_events = 1 if caps_data.get("has_events") else 0
        cap.raw_capabilities = caps_data

    db.commit()
    return report
