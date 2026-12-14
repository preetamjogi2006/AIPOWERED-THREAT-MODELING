from sqlalchemy import (
    Column, Integer, String, Text, DateTime, SmallInteger,
    ForeignKey, JSON, func
)
from sqlalchemy.orm import relationship
from app.core.database import Base, portable_enum


class CCTVDevice(Base):
    __tablename__ = "cctv_devices"

    id = Column(Integer, primary_key=True, index=True)
    owner_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    camera_name = Column(String(255), nullable=False)
    manufacturer = Column(String(255))
    model = Column(String(255))
    ip_address = Column(String(45), nullable=False, index=True)
    port = Column(Integer, default=80)
    installation_location = Column(String(500))
    camera_type = Column(portable_enum("dome", "bullet", "ptz", "fisheye", "box", "other"), default="dome")
    connection_type = Column(portable_enum("wired", "wireless", "poe", "other"), default="wired")
    onvif_username = Column(String(255))
    onvif_password_enc = Column(String(512))
    rtsp_url = Column(String(1000))
    monitoring_status = Column(portable_enum("active", "inactive", "maintenance"), default="active")
    connection_status = Column(portable_enum("online", "offline", "unknown"), default="unknown")
    last_seen = Column(DateTime)
    supports_onvif = Column(SmallInteger, default=0)
    supports_rtsp = Column(SmallInteger, default=0)
    supports_https = Column(SmallInteger, default=0)
    firmware_version = Column(String(100))
    serial_number = Column(String(255))
    notes = Column(Text)
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())

    owner = relationship("User", back_populates="devices")
    capabilities = relationship("CameraCapability", back_populates="device", uselist=False, cascade="all, delete")
    security_events = relationship("SecurityEvent", back_populates="device")
    incidents = relationship("SecurityIncident", back_populates="device")


class CameraCapability(Base):
    __tablename__ = "camera_capabilities"

    id = Column(Integer, primary_key=True)
    device_id = Column(Integer, ForeignKey("cctv_devices.id", ondelete="CASCADE"), unique=True, nullable=False)
    ptz = Column(SmallInteger, default=0)
    two_way_audio = Column(SmallInteger, default=0)
    motion_detection = Column(SmallInteger, default=0)
    night_vision = Column(SmallInteger, default=0)
    onvif_events = Column(SmallInteger, default=0)
    raw_capabilities = Column(JSON)
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())

    device = relationship("CCTVDevice", back_populates="capabilities")


class MonitoringGateway(Base):
    __tablename__ = "monitoring_gateways"

    id = Column(Integer, primary_key=True, index=True)
    gateway_name = Column(String(255), nullable=False)
    api_key_hash = Column(String(512), nullable=False)
    owner_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    description = Column(Text)
    connection_type = Column(portable_enum("mirror_port", "network_tap", "firewall_telemetry", "other"), default="mirror_port")
    ip_address = Column(String(45))
    status = Column(portable_enum("active", "inactive", "error"), default="inactive")
    last_heartbeat = Column(DateTime)
    last_event_time = Column(DateTime)
    version = Column(String(50))
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())

    owner = relationship("User", back_populates="gateways")
    security_events = relationship("SecurityEvent", back_populates="gateway")
