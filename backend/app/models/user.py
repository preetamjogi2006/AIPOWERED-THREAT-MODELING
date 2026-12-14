"""SQLAlchemy ORM models."""
from sqlalchemy import (
    Column, Integer, String, Text, DateTime, BigInteger,
    ForeignKey, SmallInteger, JSON, func
)
from sqlalchemy.orm import relationship
from app.core.database import Base, portable_enum
import enum


class UserRole(str, enum.Enum):
    central_authority_admin = "central_authority_admin"
    cctv_owner = "cctv_owner"


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(100), unique=True, nullable=False, index=True)
    email = Column(String(255), unique=True, nullable=False)
    password_hash = Column(String(255), nullable=False)
    role = Column(portable_enum("central_authority_admin", "cctv_owner"), nullable=False, default="cctv_owner")
    full_name = Column(String(255))
    phone = Column(String(30))
    is_active = Column(SmallInteger, default=1)
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())

    devices = relationship("CCTVDevice", back_populates="owner", cascade="all, delete")
    gateways = relationship("MonitoringGateway", back_populates="owner", cascade="all, delete")
    notifications = relationship("Notification", back_populates="recipient")
    reports = relationship("SecurityReport", back_populates="generated_by_user")
    audit_logs = relationship("AuditLog", back_populates="user")
    reset_tokens = relationship("PasswordResetToken", back_populates="user", cascade="all, delete")


class PasswordResetToken(Base):
    __tablename__ = "password_reset_tokens"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    token_hash = Column(String(128), unique=True, nullable=False, index=True)
    expires_at = Column(DateTime, nullable=False)
    used = Column(SmallInteger, default=0, nullable=False)
    created_at = Column(DateTime, server_default=func.now())

    user = relationship("User", back_populates="reset_tokens")
