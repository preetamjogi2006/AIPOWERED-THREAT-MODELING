from sqlalchemy import (
    Column, Integer, BigInteger, String, Text, DateTime,
    SmallInteger, ForeignKey, JSON, func
)
from sqlalchemy.orm import relationship
from app.core.database import Base, portable_enum


class SecurityEvent(Base):
    __tablename__ = "security_events"

    id = Column(BigInteger, primary_key=True, index=True)
    device_id = Column(Integer, ForeignKey("cctv_devices.id", ondelete="SET NULL"), index=True)
    gateway_id = Column(Integer, ForeignKey("monitoring_gateways.id", ondelete="SET NULL"))
    source_ip = Column(String(45), index=True)
    destination_ip = Column(String(45))
    event_type = Column(
        portable_enum("failed_login", "rtsp_attempt", "auth_failure",
             "unknown_ip_access", "stream_session", "port_scan",
             "connection_attempt", "onvif_event", "gateway_event",
             "config_tampering", "untraced_access", "stream_exposure",
             "privilege_escalation", "other"),
        nullable=False, index=True
    )
    protocol = Column(String(50))
    port = Column(Integer)
    raw_data = Column(JSON)
    event_time = Column(DateTime, server_default=func.now(), index=True)
    is_simulated = Column(SmallInteger, default=0)
    processed = Column(SmallInteger, default=0, index=True)
    created_at = Column(DateTime, server_default=func.now())

    device = relationship("CCTVDevice", back_populates="security_events")
    gateway = relationship("MonitoringGateway", back_populates="security_events")
    evidence = relationship("IncidentEvidence", back_populates="event")


class DetectionRule(Base):
    __tablename__ = "detection_rules"

    id = Column(Integer, primary_key=True)
    rule_name = Column(String(255), nullable=False)
    description = Column(Text)
    event_type = Column(String(100))
    threshold = Column(Integer, default=5)
    time_window_seconds = Column(Integer, default=120)
    severity = Column(portable_enum("low", "medium", "high", "critical"), default="medium")
    is_active = Column(SmallInteger, default=1)
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())

    incidents = relationship("SecurityIncident", back_populates="rule")


class SecurityIncident(Base):
    __tablename__ = "security_incidents"

    id = Column(Integer, primary_key=True, index=True)
    incident_ref = Column(String(50), unique=True, nullable=False)
    device_id = Column(Integer, ForeignKey("cctv_devices.id", ondelete="SET NULL"), index=True)
    source_ip = Column(String(45))
    event_category = Column(String(100), nullable=False)
    detection_method = Column(
        portable_enum("direct_camera", "network_gateway", "correlation", "manual"),
        nullable=False
    )
    severity = Column(portable_enum("low", "medium", "high", "critical"), nullable=False, index=True)
    confidence = Column(SmallInteger, default=50)
    status = Column(portable_enum("open", "investigating", "resolved", "false_positive"), default="open", index=True)
    description = Column(Text)
    recommended_action = Column(Text)
    rule_id = Column(Integer, ForeignKey("detection_rules.id", ondelete="SET NULL"))
    is_simulated = Column(SmallInteger, default=0)
    detected_at = Column(DateTime, server_default=func.now(), index=True)
    resolved_at = Column(DateTime)
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())

    device = relationship("CCTVDevice", back_populates="incidents")
    rule = relationship("DetectionRule", back_populates="incidents")
    evidence = relationship("IncidentEvidence", back_populates="incident", cascade="all, delete")
    notifications = relationship("Notification", back_populates="incident", cascade="all, delete")
    ai_analysis = relationship("AIAnalysisResult", back_populates="incident", uselist=False, cascade="all, delete")
    reports = relationship("SecurityReport", back_populates="incident")


class IncidentEvidence(Base):
    __tablename__ = "incident_evidence"

    id = Column(Integer, primary_key=True)
    incident_id = Column(Integer, ForeignKey("security_incidents.id", ondelete="CASCADE"), nullable=False, index=True)
    event_id = Column(BigInteger, ForeignKey("security_events.id", ondelete="SET NULL"))
    evidence_type = Column(String(100))
    description = Column(Text)
    raw_data = Column(JSON)
    created_at = Column(DateTime, server_default=func.now())

    incident = relationship("SecurityIncident", back_populates="evidence")
    event = relationship("SecurityEvent", back_populates="evidence")


class Notification(Base):
    __tablename__ = "notifications"

    id = Column(Integer, primary_key=True)
    incident_id = Column(Integer, ForeignKey("security_incidents.id", ondelete="CASCADE"), nullable=False, index=True)
    recipient_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    notification_type = Column(portable_enum("websocket", "email", "sms"), nullable=False)
    status = Column(portable_enum("pending", "sent", "delivered", "failed", "acknowledged"), default="pending")
    message = Column(Text)
    sent_at = Column(DateTime)
    acknowledged_at = Column(DateTime)
    created_at = Column(DateTime, server_default=func.now())

    incident = relationship("SecurityIncident", back_populates="notifications")
    recipient = relationship("User", back_populates="notifications")
    delivery_logs = relationship("NotificationDeliveryLog", back_populates="notification", cascade="all, delete")


class NotificationDeliveryLog(Base):
    __tablename__ = "notification_delivery_logs"

    id = Column(Integer, primary_key=True)
    notification_id = Column(Integer, ForeignKey("notifications.id", ondelete="CASCADE"), nullable=False, index=True)
    attempt_number = Column(Integer, default=1)
    status = Column(portable_enum("success", "failed"), nullable=False)
    error_message = Column(Text)
    attempted_at = Column(DateTime, server_default=func.now())

    notification = relationship("Notification", back_populates="delivery_logs")


class AIAnalysisResult(Base):
    __tablename__ = "ai_analysis_results"

    id = Column(Integer, primary_key=True)
    incident_id = Column(Integer, ForeignKey("security_incidents.id", ondelete="CASCADE"), unique=True, nullable=False, index=True)
    what_happened = Column(Text)
    why_suspicious = Column(Text)
    security_impact = Column(Text)
    severity_assessment = Column(Text)
    investigation_guidance = Column(Text)
    recommended_actions = Column(Text)
    risk_summary = Column(Text)
    mitigation_suggestions = Column(Text)
    raw_response = Column(Text)
    model_used = Column(String(100))
    tokens_used = Column(Integer)
    analyzed_at = Column(DateTime, server_default=func.now())

    incident = relationship("SecurityIncident", back_populates="ai_analysis")


class SecurityReport(Base):
    __tablename__ = "security_reports"

    id = Column(Integer, primary_key=True)
    report_ref = Column(String(50), unique=True, nullable=False)
    incident_id = Column(Integer, ForeignKey("security_incidents.id"), nullable=False, index=True)
    generated_by = Column(Integer, ForeignKey("users.id"), nullable=False)
    file_path = Column(String(1000))
    file_size_bytes = Column(Integer)
    investigation_status = Column(String(100), default="Under Review")
    generated_at = Column(DateTime, server_default=func.now())

    incident = relationship("SecurityIncident", back_populates="reports")
    generated_by_user = relationship("User", back_populates="reports")


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id = Column(BigInteger, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"))
    action = Column(String(255), nullable=False)
    resource_type = Column(String(100))
    resource_id = Column(Integer)
    details = Column(JSON)
    ip_address = Column(String(45))
    created_at = Column(DateTime, server_default=func.now())

    user = relationship("User", back_populates="audit_logs")


class StrideThreat(Base):
    __tablename__ = "stride_threats"

    id = Column(Integer, primary_key=True, index=True)
    threat_ref = Column(String(50), unique=True, nullable=False)
    incident_id = Column(Integer, ForeignKey("security_incidents.id", ondelete="CASCADE"), index=True)
    device_id = Column(Integer, ForeignKey("cctv_devices.id", ondelete="SET NULL"), index=True)
    stride_category = Column(
        portable_enum(
            "Spoofing",
            "Tampering",
            "Repudiation",
            "Information Disclosure",
            "Denial of Service",
            "Elevation of Privilege",
        ),
        nullable=False,
        index=True,
    )
    affected_component = Column(String(255), nullable=False)
    threat_description = Column(Text, nullable=False)
    evidence = Column(Text)
    event_timestamp = Column(DateTime)
    likelihood = Column(SmallInteger, nullable=False, default=3)
    impact = Column(SmallInteger, nullable=False, default=3)
    risk_score = Column(SmallInteger, nullable=False, default=9)
    severity = Column(portable_enum("low", "medium", "high", "critical"), nullable=False, default="medium")
    ai_analysis = Column(Text)
    recommended_mitigation = Column(Text)
    validation_status = Column(
        portable_enum("Passed", "Failed", "Not Tested", "Unsupported"),
        nullable=False,
        default="Not Tested",
    )
    is_simulated = Column(SmallInteger, default=0)
    created_at = Column(DateTime, server_default=func.now())

    incident = relationship("SecurityIncident")
    device = relationship("CCTVDevice")


class SecurityValidationResult(Base):
    __tablename__ = "security_validation_results"

    id = Column(Integer, primary_key=True, index=True)
    device_id = Column(Integer, ForeignKey("cctv_devices.id", ondelete="CASCADE"), nullable=False, index=True)
    incident_id = Column(Integer, ForeignKey("security_incidents.id", ondelete="SET NULL"))
    check_name = Column(String(100), nullable=False)
    status = Column(
        portable_enum("Passed", "Failed", "Not Tested", "Unsupported"),
        nullable=False,
        default="Not Tested",
    )
    details = Column(Text)
    is_simulated = Column(SmallInteger, default=0)
    checked_at = Column(DateTime, server_default=func.now())

    device = relationship("CCTVDevice")
