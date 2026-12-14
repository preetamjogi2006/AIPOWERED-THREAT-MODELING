"""
Intrusion Detection Engine
Analyzes security events against configured detection rules.
"""
import logging
import uuid
from datetime import datetime, timedelta
from typing import List, Optional
from sqlalchemy.orm import Session
from sqlalchemy import func
from app.models.security import (
    SecurityEvent, DetectionRule, SecurityIncident,
    IncidentEvidence, Notification
)
from app.models.device import CCTVDevice
from app.models.user import User

logger = logging.getLogger(__name__)


def generate_incident_ref() -> str:
    ts = datetime.utcnow().strftime("%Y%m%d%H%M%S")
    uid = str(uuid.uuid4())[:6].upper()
    return f"INC-{ts}-{uid}"


def run_detection_engine(db: Session, event: SecurityEvent) -> Optional[SecurityIncident]:
    """
    Analyze a single security event against all active detection rules.
    Returns a new SecurityIncident if a rule is triggered, else None.
    """
    rules = db.query(DetectionRule).filter(DetectionRule.is_active == 1).all()

    for rule in rules:
        if rule.event_type and rule.event_type != event.event_type:
            continue

        # Count matching events in the time window
        window_start = datetime.utcnow() - timedelta(seconds=rule.time_window_seconds)
        count_query = db.query(func.count(SecurityEvent.id)).filter(
            SecurityEvent.event_type == event.event_type,
            SecurityEvent.event_time >= window_start,
        )
        if event.source_ip:
            count_query = count_query.filter(SecurityEvent.source_ip == event.source_ip)
        if event.device_id:
            count_query = count_query.filter(SecurityEvent.device_id == event.device_id)

        count = count_query.scalar()

        if count >= rule.threshold:
            # Check for duplicate open incident
            existing = db.query(SecurityIncident).filter(
                SecurityIncident.device_id == event.device_id,
                SecurityIncident.source_ip == event.source_ip,
                SecurityIncident.event_category == rule.rule_name,
                SecurityIncident.status == "open",
                SecurityIncident.detected_at >= window_start,
            ).first()
            if existing:
                # Add evidence to existing incident
                ev = IncidentEvidence(
                    incident_id=existing.id,
                    event_id=event.id,
                    evidence_type="corroborating_event",
                    description=f"Additional {event.event_type} from {event.source_ip}",
                    raw_data=event.raw_data,
                )
                db.add(ev)
                db.commit()
                return None  # No new incident

            # Build description
            device = db.query(CCTVDevice).filter(CCTVDevice.id == event.device_id).first()
            camera_name = device.camera_name if device else "Unknown Camera"
            camera_ip = device.ip_address if device else "Unknown"

            desc = (
                f"{rule.description}. "
                f"Detected {count} occurrences of '{event.event_type}' "
                f"from {event.source_ip or 'unknown'} "
                f"targeting {camera_name} ({camera_ip}) "
                f"within {rule.time_window_seconds}s. "
                f"Threshold: {rule.threshold}."
            )

            recommended = _get_recommended_action(rule.severity, event.event_type)

            incident = SecurityIncident(
                incident_ref=generate_incident_ref(),
                device_id=event.device_id,
                source_ip=event.source_ip,
                event_category=rule.rule_name,
                detection_method="network_gateway" if event.gateway_id else "direct_camera",
                severity=rule.severity,
                confidence=_calculate_confidence(count, rule.threshold),
                status="open",
                description=desc,
                recommended_action=recommended,
                rule_id=rule.id,
                is_simulated=event.is_simulated,
                detected_at=datetime.utcnow(),
            )
            db.add(incident)
            db.flush()  # get incident.id

            # Add primary evidence
            ev = IncidentEvidence(
                incident_id=incident.id,
                event_id=event.id,
                evidence_type="triggering_event",
                description=f"Triggered by {event.event_type} from {event.source_ip}",
                raw_data=event.raw_data,
            )
            db.add(ev)
            db.commit()
            db.refresh(incident)

            logger.warning(f"[IDS] New incident {incident.incident_ref} | {rule.rule_name} | {rule.severity.upper()}")
            return incident

    return None


def _calculate_confidence(count: int, threshold: int) -> int:
    """Calculate detection confidence (50–98)."""
    ratio = min(count / threshold, 5)
    confidence = int(50 + (ratio / 5) * 48)
    return min(confidence, 98)


def _get_recommended_action(severity: str, event_type: str) -> str:
    actions = {
        "critical": (
            "IMMEDIATE ACTION REQUIRED: Block the source IP at the firewall. "
            "Notify the security team. Review camera access logs. "
            "Consider temporarily disabling remote access to the camera."
        ),
        "high": (
            "Block the source IP. Review all camera logs. "
            "Verify no unauthorized access was granted. "
            "Change camera credentials if authentication was targeted."
        ),
        "medium": (
            "Monitor the source IP closely. Add to watchlist. "
            "Review network logs for related activity. "
            "Consider rate limiting connections from this IP."
        ),
        "low": (
            "Log and monitor. No immediate action required unless activity escalates. "
            "Review during next scheduled security audit."
        ),
    }
    return actions.get(severity, "Review and monitor.")
