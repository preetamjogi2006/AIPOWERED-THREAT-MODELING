"""
STRIDE Threat Modeling & Safe Security Validation Service for IP CCTV Cameras.
"""
import json
import logging
import uuid
from datetime import datetime
from typing import Dict, List, Optional, Tuple
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models.device import CCTVDevice
from app.models.security import (
    SecurityEvent,
    SecurityIncident,
    SecurityValidationResult,
    StrideThreat,
)

logger = logging.getLogger(__name__)
settings = get_settings()

STRIDE_CATEGORIES = [
    "Spoofing",
    "Tampering",
    "Repudiation",
    "Information Disclosure",
    "Denial of Service",
    "Elevation of Privilege",
]


def calculate_risk(likelihood: int, impact: int) -> Tuple[int, str]:
    """Calculate Risk Score = Likelihood x Impact (1-25) and severity level."""
    l_val = max(1, min(5, int(likelihood)))
    i_val = max(1, min(5, int(impact)))
    score = l_val * i_val
    if score <= 4:
        severity = "low"
    elif score <= 9:
        severity = "medium"
    elif score <= 16:
        severity = "high"
    else:
        severity = "critical"
    return score, severity


def _generate_threat_ref() -> str:
    ts = datetime.utcnow().strftime("%Y%m%d%H%M%S")
    uid = str(uuid.uuid4())[:5].upper()
    return f"THR-{ts}-{uid}"


def _build_observed_evidence(incident: SecurityIncident, device: Optional[CCTVDevice]) -> str:
    parts = [
        f"Incident Ref: {incident.incident_ref}",
        f"Event Category: {incident.event_category}",
        f"Detection Method: {incident.detection_method}",
        f"Source IP: {incident.source_ip or 'Not identified'}",
        f"Observed Description: {incident.description or 'N/A'}",
    ]
    if device:
        parts.append(
            f"Target Camera: {device.camera_name} ({device.ip_address}:{device.port}), "
            f"Status={device.connection_status}, HTTPS={bool(device.supports_https)}, "
            f"RTSP={bool(device.supports_rtsp)}, ONVIF={bool(device.supports_onvif)}"
        )
    if incident.evidence:
        ev_list = [f"[{e.evidence_type}] {e.description}" for e in incident.evidence[:5]]
        parts.append("Event Evidence: " + "; ".join(ev_list))
    if incident.is_simulated:
        parts.append("Source Classification: SIMULATED DEMONSTRATION EVENT")
    return " | ".join(parts)


def _deterministic_stride_mapping(
    incident: SecurityIncident, device: Optional[CCTVDevice]
) -> List[Dict]:
    """
    Evidence-based STRIDE classification for IP CCTV cameras.
    Distinguishes observed evidence from inferred threats.
    """
    cat_lower = (incident.event_category or "").lower()
    desc_lower = (incident.description or "").lower()
    combined = f"{cat_lower} {desc_lower}"

    threats: List[Dict] = []

    if any(k in combined for k in ("brute force", "failed_login", "auth_failure", "unknown ip", "unknown_ip", "spoof")):
        threats.append({
            "stride_category": "Spoofing",
            "affected_component": "CCTV Authentication & Identity Interface (HTTP/ONVIF)",
            "threat_description": (
                "Potential unauthorized identity or device impersonation against the CCTV camera authentication interface. "
                "Observed failed login or unknown-IP access attempts indicate an unverified source attempting to authenticate."
            ),
            "likelihood": 4 if incident.severity in ("high", "critical") else 3,
            "impact": 4,
            "ai_analysis": (
                "Observed Evidence: Repeated authentication failures or unknown-IP connection attempts recorded. "
                "Inferred Threat: An attacker may be attempting credential stuffing or IP/identity spoofing to impersonate an authorized operator. "
                "Note: Connection attempts alone do not prove successful video access."
            ),
            "recommended_mitigation": (
                "Enforce strong unique ONVIF/HTTP passwords, restrict camera management access to an isolated VLAN or allowlisted management IPs, "
                "and enable account lockout after repeated failures."
            ),
        })

    if any(k in combined for k in ("tamper", "config_tampering", "firmware", "config_change")):
        threats.append({
            "stride_category": "Tampering",
            "affected_component": "CCTV Configuration, Firmware & Video Integrity",
            "threat_description": (
                "Potential unauthorized modification of CCTV camera settings, firmware image, or video recording pipeline."
            ),
            "likelihood": 3,
            "impact": 5,
            "ai_analysis": (
                "Observed Evidence: Configuration/firmware tampering indicator recorded for the registered CCTV device. "
                "Inferred Threat: Unauthorized changes could disable recording, alter motion zones, or introduce malicious firmware."
            ),
            "recommended_mitigation": (
                "Verify camera configuration and firmware hash against vendor-signed releases, lock administrative configuration interfaces, "
                "and alert on any ONVIF configuration change events."
            ),
        })

    if any(k in combined for k in ("repudiation", "untraced", "untraced_access")) or not incident.source_ip:
        threats.append({
            "stride_category": "Repudiation",
            "affected_component": "CCTV Audit Logging & Session Attribution",
            "threat_description": (
                "Security actions or access attempts lack complete source attribution or tamper-evident audit trail."
            ),
            "likelihood": 3,
            "impact": 3,
            "ai_analysis": (
                "Observed Evidence: Access event recorded without verified user identity or complete source attribution. "
                "Inferred Threat: Without centralized syslog/audit correlation, an actor could deny performing camera configuration or access actions."
            ),
            "recommended_mitigation": (
                "Enable centralized NTP-synchronized syslog forwarding from the CCTV camera and monitoring gateway, "
                "and disable shared generic operator accounts."
            ),
        })

    if any(k in combined for k in ("stream_exposure", "stream_session", "information disclosure", "rtsp")) or (
        device and device.connection_status == "online" and not device.supports_https
    ):
        threats.append({
            "stride_category": "Information Disclosure",
            "affected_component": "RTSP Video Stream & Management Transport (HTTP/RTSP)",
            "threat_description": (
                "Potential exposure of CCTV video feeds, RTSP credentials, or device metadata over unencrypted or unauthorized channels."
            ),
            "likelihood": 4 if "stream_exposure" in combined else 3,
            "impact": 4,
            "ai_analysis": (
                "Observed Evidence: RTSP/stream-related event or unencrypted HTTP management surface observed on the camera. "
                "Inferred Threat: Unencrypted RTSP/HTTP traffic or unauthorized stream access may expose live surveillance footage or credentials."
            ),
            "recommended_mitigation": (
                "Enable HTTPS/TLS for camera management, use RTSP over TLS/VPN where supported, "
                "and block direct external access to port 554."
            ),
        })

    if any(k in combined for k in ("flood", "rtsp_attempt", "port_scan", "denial of service", "dos", "storm")):
        threats.append({
            "stride_category": "Denial of Service",
            "affected_component": "CCTV Network Stack & RTSP Streaming Engine",
            "threat_description": (
                "High-rate connection attempts, RTSP floods, or port scans threatening camera availability and video continuity."
            ),
            "likelihood": 4,
            "impact": 4,
            "ai_analysis": (
                "Observed Evidence: Repeated RTSP attempts, port scan probes, or connection storm detected within a short window. "
                "Inferred Threat: Embedded IP cameras have limited CPU/socket capacity and can drop video frames or become unreachable under connection floods."
            ),
            "recommended_mitigation": (
                "Apply rate limiting and connection throttling on the switch/firewall, segment cameras on a dedicated surveillance VLAN, "
                "and block offending source IPs."
            ),
        })

    if any(k in combined for k in ("privilege", "privilege_escalation", "elevation", "admin")):
        threats.append({
            "stride_category": "Elevation of Privilege",
            "affected_component": "CCTV Role-Based Access & ONVIF Admin Control",
            "threat_description": (
                "Attempt to gain unauthorized administrative privileges or execute privileged ONVIF/PTZ/system commands."
            ),
            "likelihood": 3,
            "impact": 5,
            "ai_analysis": (
                "Observed Evidence: Privilege escalation or unauthorized administrative control attempt recorded. "
                "Inferred Threat: If successful, an attacker could take full control of camera feeds, delete logs, or pivot within the CCTV subnet."
            ),
            "recommended_mitigation": (
                "Enforce least-privilege operator roles, audit administrator accounts, rotate ONVIF admin credentials, "
                "and restrict admin endpoints to trusted management hosts."
            ),
        })

    # Fallback if none of the specific keywords matched
    if not threats:
        threats.append({
            "stride_category": "Spoofing",
            "affected_component": "CCTV Network & Access Interface",
            "threat_description": f"Suspicious CCTV security activity classified under {incident.event_category}.",
            "likelihood": 3,
            "impact": 3,
            "ai_analysis": (
                f"Observed Evidence: {incident.description}. "
                "Inferred Threat: Further inspection of camera logs and gateway telemetry is recommended."
            ),
            "recommended_mitigation": incident.recommended_action or "Review camera logs and restrict network access.",
        })

    return threats


async def generate_stride_threats_for_incident(incident_id: int, db: Session) -> List[StrideThreat]:
    """
    Classify an incident into STRIDE threats using OpenAI (if configured)
    with strict anti-hallucination rules, or deterministic evidence-based mapping.
    """
    incident = db.query(SecurityIncident).filter(SecurityIncident.id == incident_id).first()
    if not incident:
        raise ValueError(f"Incident {incident_id} not found")

    existing = db.query(StrideThreat).filter(StrideThreat.incident_id == incident_id).all()
    if existing:
        return existing

    device = incident.device
    evidence_text = _build_observed_evidence(incident, device)
    classified: List[Dict] = []

    if settings.OPENAI_API_KEY:
        try:
            from openai import OpenAI

            client = OpenAI(api_key=settings.OPENAI_API_KEY)
            prompt = f"""You are a senior CCTV cybersecurity engineer performing STRIDE threat modeling for an IP-based CCTV camera.
Analyze ONLY the verified evidence below. Do NOT invent camera logs, CVEs, vulnerabilities, or test results.
Clearly distinguish observed evidence from inferred threats and recommendations.

VERIFIED EVIDENCE:
{evidence_text}

Return a JSON object with a "threats" array. Each item must have:
- "stride_category": one of {json.dumps(STRIDE_CATEGORIES)}
- "affected_component": specific CCTV component affected
- "threat_description": concise threat description
- "likelihood": integer 1 to 5
- "impact": integer 1 to 5
- "ai_analysis": explanation distinguishing observed evidence, inferred threat, and rating rationale
- "recommended_mitigation": actionable CCTV-specific mitigation
"""
            resp = client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[
                    {"role": "system", "content": "You are a CCTV embedded security analyst using the STRIDE framework."},
                    {"role": "user", "content": prompt},
                ],
                temperature=0.2,
                max_tokens=1400,
                response_format={"type": "json_object"},
            )
            parsed = json.loads(resp.choices[0].message.content)
            for item in parsed.get("threats", []):
                if item.get("stride_category") in STRIDE_CATEGORIES:
                    classified.append(item)
        except Exception as exc:
            logger.warning(f"OpenAI STRIDE classification failed, using deterministic fallback: {exc}")

    if not classified:
        classified = _deterministic_stride_mapping(incident, device)

    # Check existing validation status for this device if any
    latest_val = None
    if device:
        latest_val = (
            db.query(SecurityValidationResult)
            .filter(SecurityValidationResult.device_id == device.id)
            .order_by(SecurityValidationResult.checked_at.desc())
            .first()
        )
    default_val_status = latest_val.status if latest_val else "Not Tested"

    created: List[StrideThreat] = []
    for item in classified:
        l_val = max(1, min(5, int(item.get("likelihood", 3))))
        i_val = max(1, min(5, int(item.get("impact", 3))))
        score, sev = calculate_risk(l_val, i_val)

        threat = StrideThreat(
            threat_ref=_generate_threat_ref(),
            incident_id=incident.id,
            device_id=device.id if device else None,
            stride_category=item["stride_category"],
            affected_component=item.get("affected_component", "CCTV Camera Interface"),
            threat_description=item.get("threat_description", ""),
            evidence=evidence_text,
            event_timestamp=incident.detected_at,
            likelihood=l_val,
            impact=i_val,
            risk_score=score,
            severity=sev,
            ai_analysis=item.get("ai_analysis", ""),
            recommended_mitigation=item.get("recommended_mitigation", ""),
            validation_status=default_val_status,
            is_simulated=incident.is_simulated,
        )
        db.add(threat)
        created.append(threat)

    db.commit()
    for t in created:
        db.refresh(t)
    return created


def run_safe_validation(
    device_id: int, db: Session, incident_id: Optional[int] = None
) -> List[SecurityValidationResult]:
    """
    Perform safe, non-destructive security validation checks using recorded
    camera metadata and connectivity state. Never fakes a Passed status.
    """
    device = db.query(CCTVDevice).filter(CCTVDevice.id == device_id).first()
    if not device:
        raise ValueError(f"CCTV device {device_id} not found")

    tested = device.connection_status in ("online", "offline")

    checks: List[Tuple[str, str, str]] = []

    # 1. Authentication Security
    if device.onvif_username and device.onvif_password_enc:
        checks.append((
            "Authentication Security",
            "Passed",
            "ONVIF username and encrypted credential are configured for this camera.",
        ))
    else:
        checks.append((
            "Authentication Security",
            "Failed",
            "Camera ONVIF credentials are not configured; authenticated management cannot be verified.",
        ))

    # 2. Role-Based Access Control
    if device.owner_id:
        checks.append((
            "Role-Based Access Control",
            "Passed",
            f"Device is bound to authorized owner ID {device.owner_id} with role-based access enforcement.",
        ))
    else:
        checks.append((
            "Role-Based Access Control",
            "Failed",
            "Device lacks an assigned owner.",
        ))

    # 3. Secure Communication
    if not tested:
        checks.append((
            "Secure Communication",
            "Not Tested",
            "Run a connectivity test in Hybrid Connection first to verify HTTPS/TLS support.",
        ))
    elif device.supports_https:
        checks.append((
            "Secure Communication",
            "Passed",
            "HTTPS (port 443) responded during recorded connectivity check.",
        ))
    else:
        checks.append((
            "Secure Communication",
            "Failed",
            "HTTPS (port 443) was not detected during connectivity check; management may use unencrypted HTTP.",
        ))

    # 4. Exposed Services
    if not tested:
        checks.append((
            "Exposed Services",
            "Not Tested",
            "Run a connectivity test first to check RTSP/HTTP service exposure.",
        ))
    elif device.supports_rtsp and not device.supports_https:
        checks.append((
            "Exposed Services",
            "Failed",
            "RTSP (port 554) is reachable without HTTPS/TLS management enabled.",
        ))
    else:
        checks.append((
            "Exposed Services",
            "Passed",
            "No unencrypted RTSP-without-HTTPS exposure detected in recorded connectivity check.",
        ))

    # 5. Configuration Integrity
    if not tested:
        checks.append((
            "Configuration Integrity",
            "Not Tested",
            "Device firmware/serial has not been queried yet.",
        ))
    elif device.firmware_version or device.serial_number:
        checks.append((
            "Configuration Integrity",
            "Passed",
            f"Firmware ({device.firmware_version or 'recorded'}) and serial ({device.serial_number or 'recorded'}) retrieved via ONVIF.",
        ))
    elif device.connection_status == "online" and not device.supports_onvif:
        checks.append((
            "Configuration Integrity",
            "Unsupported",
            "ONVIF device information is unsupported or credentials were not accepted by this camera.",
        ))
    else:
        checks.append((
            "Configuration Integrity",
            "Failed",
            "Could not retrieve firmware or serial metadata while camera was offline.",
        ))

    # 6. Camera Availability
    if device.connection_status == "online":
        checks.append((
            "Camera Availability",
            "Passed",
            f"Camera is online (last seen: {device.last_seen.isoformat() if device.last_seen else 'recent'}).",
        ))
    elif device.connection_status == "offline":
        checks.append((
            "Camera Availability",
            "Failed",
            "Camera is currently offline/unreachable.",
        ))
    else:
        checks.append((
            "Camera Availability",
            "Not Tested",
            "Camera availability has not been tested yet.",
        ))

    # Replace previous checks for this device
    db.query(SecurityValidationResult).filter(
        SecurityValidationResult.device_id == device_id
    ).delete()

    created: List[SecurityValidationResult] = []
    for name, status, details in checks:
        row = SecurityValidationResult(
            device_id=device_id,
            incident_id=incident_id,
            check_name=name,
            status=status,
            details=details,
            is_simulated=0,
        )
        db.add(row)
        created.append(row)

    # Update validation_status on existing threats for this device
    overall = "Failed" if any(s == "Failed" for _, s, _ in checks) else (
        "Not Tested" if any(s == "Not Tested" for _, s, _ in checks) else "Passed"
    )
    db.query(StrideThreat).filter(StrideThreat.device_id == device_id).update(
        {"validation_status": overall}
    )

    db.commit()
    for r in created:
        db.refresh(r)
    return created
