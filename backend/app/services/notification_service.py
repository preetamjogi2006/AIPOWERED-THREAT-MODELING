"""
Notification service: WebSocket, Email, SMS alerts.
"""
import logging
import asyncio
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime
from sqlalchemy.orm import Session
from app.models.security import SecurityIncident, Notification, NotificationDeliveryLog
from app.models.user import User
from app.core.config import get_settings
from app.core.websocket_manager import manager

logger = logging.getLogger(__name__)
settings = get_settings()


def build_alert_message(incident: SecurityIncident, db: Session) -> dict:
    device = incident.device
    return {
        "alert_id": incident.id,
        "incident_ref": incident.incident_ref,
        "camera_name": device.camera_name if device else "Unknown",
        "camera_ip": device.ip_address if device else "Unknown",
        "source_ip": incident.source_ip,
        "event_type": incident.event_category,
        "severity": incident.severity,
        "detection_time": incident.detected_at.isoformat() if incident.detected_at else None,
        "description": incident.description,
        "recommended_action": incident.recommended_action,
        "is_simulated": bool(incident.is_simulated),
        "confidence": incident.confidence,
    }


async def dispatch_incident_alerts(incident: SecurityIncident, db: Session):
    """Send all notification types for a new incident."""
    alert_data = build_alert_message(incident, db)

    # Find all admin users
    admins = db.query(User).filter(
        User.role == "central_authority_admin",
        User.is_active == 1
    ).all()

    for admin in admins:
        await _send_websocket_alert(incident, admin, alert_data, db)
        await _send_email_alert(incident, admin, alert_data, db)
        if settings.TWILIO_ACCOUNT_SID and settings.TWILIO_AUTH_TOKEN and admin.phone:
            await _send_sms_alert(incident, admin, alert_data, db)


async def _send_websocket_alert(incident: SecurityIncident, recipient: User, alert_data: dict, db: Session):
    notif = Notification(
        incident_id=incident.id,
        recipient_id=recipient.id,
        notification_type="websocket",
        message=f"Security incident {incident.incident_ref}: {incident.event_category}",
        status="pending",
    )
    db.add(notif)
    db.flush()

    try:
        await manager.send_to_user(recipient.id, {"type": "security_alert", "data": alert_data})
        notif.status = "delivered"
        notif.sent_at = datetime.utcnow()
        log = NotificationDeliveryLog(
            notification_id=notif.id, attempt_number=1, status="success"
        )
    except Exception as e:
        notif.status = "failed"
        log = NotificationDeliveryLog(
            notification_id=notif.id, attempt_number=1,
            status="failed", error_message=str(e)
        )
        logger.error(f"WebSocket alert failed for user {recipient.id}: {e}")

    db.add(log)
    db.commit()


async def _send_email_alert(incident: SecurityIncident, recipient: User, alert_data: dict, db: Session):
    if not settings.SMTP_USER or not settings.SMTP_PASSWORD:
        return

    notif = Notification(
        incident_id=incident.id,
        recipient_id=recipient.id,
        notification_type="email",
        message=f"Security Alert: {incident.incident_ref}",
        status="pending",
    )
    db.add(notif)
    db.flush()

    try:
        subject = f"[SecuraEmbed] {incident.severity.upper()} Alert: {incident.event_category}"
        body = _build_email_body(alert_data)

        msg = MIMEMultipart("alternative")
        msg["Subject"] = subject
        msg["From"] = settings.EMAIL_FROM
        msg["To"] = recipient.email

        msg.attach(MIMEText(body, "html"))

        with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT) as server:
            server.starttls()
            server.login(settings.SMTP_USER, settings.SMTP_PASSWORD)
            server.sendmail(settings.SMTP_USER, recipient.email, msg.as_string())

        notif.status = "sent"
        notif.sent_at = datetime.utcnow()
        log = NotificationDeliveryLog(
            notification_id=notif.id, attempt_number=1, status="success"
        )
        logger.info(f"Email sent to {recipient.email}")
    except Exception as e:
        notif.status = "failed"
        log = NotificationDeliveryLog(
            notification_id=notif.id, attempt_number=1,
            status="failed", error_message=str(e)
        )
        logger.error(f"Email failed to {recipient.email}: {e}")

    db.add(log)
    db.commit()


async def _send_sms_alert(incident: SecurityIncident, recipient: User, alert_data: dict, db: Session):
    if not recipient.phone:
        return
    notif = Notification(
        incident_id=incident.id,
        recipient_id=recipient.id,
        notification_type="sms",
        message=f"[SecuraEmbed] {incident.severity.upper()} | {incident.event_category} | Ref: {incident.incident_ref}",
        status="pending",
    )
    db.add(notif)
    db.flush()

    try:
        from twilio.rest import Client
        client = Client(settings.TWILIO_ACCOUNT_SID, settings.TWILIO_AUTH_TOKEN)
        client.messages.create(
            body=notif.message,
            from_=settings.TWILIO_FROM_NUMBER,
            to=recipient.phone,
        )
        notif.status = "sent"
        notif.sent_at = datetime.utcnow()
        log = NotificationDeliveryLog(notification_id=notif.id, attempt_number=1, status="success")
    except Exception as e:
        notif.status = "failed"
        log = NotificationDeliveryLog(
            notification_id=notif.id, attempt_number=1,
            status="failed", error_message=str(e)
        )
        logger.error(f"SMS failed: {e}")

    db.add(log)
    db.commit()


def _build_email_body(alert: dict) -> str:
    sim_badge = "<span style='background:#ff6b00;color:white;padding:2px 8px;border-radius:4px;font-size:12px'>SIMULATED</span>" if alert.get("is_simulated") else ""
    severity_colors = {
        "critical": "#dc2626", "high": "#ea580c",
        "medium": "#ca8a04", "low": "#16a34a"
    }
    sev_color = severity_colors.get(alert["severity"], "#666")
    return f"""
<html><body style="font-family:Arial,sans-serif;background:#0f172a;color:#e2e8f0;padding:20px;">
<div style="max-width:600px;margin:0 auto;background:#1e293b;border-radius:8px;padding:24px;border:1px solid #334155;">
  <h2 style="color:#22d3ee;margin:0 0 8px">🔒 SecuraEmbed Security Alert {sim_badge}</h2>
  <p style="color:#94a3b8;margin:0 0 20px">Incident Reference: <strong style="color:#f8fafc">{alert["incident_ref"]}</strong></p>
  <table style="width:100%;border-collapse:collapse">
    <tr><td style="padding:8px 0;color:#94a3b8;width:40%">Severity</td>
        <td style="padding:8px 0;color:{sev_color};font-weight:bold">{alert["severity"].upper()}</td></tr>
    <tr><td style="padding:8px 0;color:#94a3b8">Camera</td>
        <td style="padding:8px 0;color:#f8fafc">{alert["camera_name"]} ({alert["camera_ip"]})</td></tr>
    <tr><td style="padding:8px 0;color:#94a3b8">Source IP</td>
        <td style="padding:8px 0;color:#f8fafc">{alert.get("source_ip","N/A")}</td></tr>
    <tr><td style="padding:8px 0;color:#94a3b8">Event Type</td>
        <td style="padding:8px 0;color:#f8fafc">{alert["event_type"]}</td></tr>
    <tr><td style="padding:8px 0;color:#94a3b8">Confidence</td>
        <td style="padding:8px 0;color:#f8fafc">{alert["confidence"]}%</td></tr>
    <tr><td style="padding:8px 0;color:#94a3b8">Detected At</td>
        <td style="padding:8px 0;color:#f8fafc">{alert["detection_time"]}</td></tr>
  </table>
  <div style="background:#0f172a;border-radius:4px;padding:16px;margin:16px 0;border-left:4px solid {sev_color}">
    <p style="margin:0;color:#cbd5e1">{alert["description"]}</p>
  </div>
  <div style="background:#0f172a;border-radius:4px;padding:16px">
    <p style="margin:0 0 8px;color:#22d3ee;font-weight:bold">Recommended Action</p>
    <p style="margin:0;color:#94a3b8">{alert["recommended_action"]}</p>
  </div>
  <p style="margin:20px 0 0;color:#475569;font-size:12px">SecuraEmbed – AI-Powered CCTV Security Monitoring System</p>
</div>
</body></html>"""
