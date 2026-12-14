"""
SecuraEmbed FastAPI Application Entry Point
"""
import os
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.exc import OperationalError

from app.core.config import get_settings
from app.core.database import engine, Base, SessionLocal
from app.core.security import hash_password

# Import all models to register them with Base
from app.models import user, device, security  # noqa

from app.api import auth, devices, incidents, notifications, ai_analysis, reports, gateways, websocket

settings = get_settings()


def init_database():
    """Create all tables and seed default admin if needed."""
    try:
        Base.metadata.create_all(bind=engine)
        db = SessionLocal()
        try:
            from app.models.user import User
            from app.models.security import DetectionRule

            # Create default admin or replace placeholder hash from schema.sql
            admin = db.query(User).filter(User.username == "admin").first()
            if not admin:
                admin = User(
                    username="admin",
                    email="admin@securaembed.local",
                    password_hash=hash_password("Admin@SecuraEmbed1"),
                    role="central_authority_admin",
                    full_name="Central Authority Admin",
                )
                db.add(admin)
                db.commit()
                print("[SecuraEmbed] Default admin created: admin / Admin@SecuraEmbed1")
            elif admin.password_hash == "$2b$12$PLACEHOLDER_HASH_REPLACE_ON_INIT":
                admin.password_hash = hash_password("Admin@SecuraEmbed1")
                db.commit()
                print("[SecuraEmbed] Default admin password initialized: admin / Admin@SecuraEmbed1")

            # Ensure STRIDE simulation event types exist in MySQL ENUM
            if engine.dialect.name == "mysql":
                try:
                    from sqlalchemy import text
                    db.execute(text(
                        "ALTER TABLE security_events MODIFY COLUMN event_type ENUM("
                        "'failed_login','rtsp_attempt','auth_failure',"
                        "'unknown_ip_access','stream_session','port_scan',"
                        "'connection_attempt','onvif_event','gateway_event',"
                        "'config_tampering','untraced_access','stream_exposure',"
                        "'privilege_escalation','other') NOT NULL"
                    ))
                    db.commit()
                except Exception:
                    db.rollback()

            # Seed detection rules if missing
            extra_rules = [
                ("Brute Force Login", "Repeated failed login attempts from the same IP", "failed_login", 5, 120, "high"),
                ("Unknown IP Access", "Unknown IP repeatedly accessing CCTV services", "unknown_ip_access", 3, 300, "high"),
                ("RTSP Flood", "Repeated RTSP connection attempts from same IP", "rtsp_attempt", 10, 60, "medium"),
                ("Authentication Failure Storm", "Multiple authentication failures in short window", "auth_failure", 5, 60, "critical"),
                ("Port Scan Detection", "Systematic port scanning against camera IPs", "port_scan", 20, 30, "high"),
                ("Configuration Tampering Attempt", "Unauthorized CCTV configuration or firmware tampering indicator", "config_tampering", 2, 180, "critical"),
                ("Untraced Access (Repudiation)", "Unattributed CCTV access lacking source/user audit trail", "untraced_access", 3, 180, "medium"),
                ("Unauthorized Stream Exposure", "Potential unencrypted or unauthorized RTSP video stream exposure", "stream_exposure", 2, 120, "high"),
                ("Privilege Escalation Attempt", "Attempt to gain unauthorized administrative or ONVIF privileges", "privilege_escalation", 2, 120, "critical"),
            ]
            existing_names = {r.rule_name for r in db.query(DetectionRule).all()}
            for name, desc, ev_type, thresh, win, sev in extra_rules:
                if name not in existing_names:
                    db.add(DetectionRule(
                        rule_name=name,
                        description=desc,
                        event_type=ev_type,
                        threshold=thresh,
                        time_window_seconds=win,
                        severity=sev,
                    ))
            db.commit()
        finally:
            db.close()
    except OperationalError as e:
        print(f"[SecuraEmbed] Database connection failed: {e}")
        print("[SecuraEmbed] Make sure MySQL (XAMPP) is running and DB credentials are correct in .env")


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_database()
    yield


app = FastAPI(
    title="SecuraEmbed API",
    description="AI-Powered CCTV Security Monitoring and Intrusion Detection System",
    version="1.0.0",
    lifespan=lifespan,
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register routers
app.include_router(auth.router)
app.include_router(devices.router)
app.include_router(incidents.router)
app.include_router(notifications.router)
app.include_router(ai_analysis.router)
app.include_router(reports.router)
app.include_router(gateways.router)
app.include_router(websocket.router)


@app.get("/")
def root():
    return {
        "app": "SecuraEmbed",
        "version": "1.0.0",
        "status": "running",
        "description": "AI-Powered CCTV Security Monitoring and Intrusion Detection System",
    }


@app.get("/health")
def health():
    return {"status": "healthy"}
