"""AI Threat Analysis & STRIDE Threat Modeling routes."""
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.device import CCTVDevice
from app.models.security import (
    AIAnalysisResult,
    SecurityIncident,
    SecurityValidationResult,
    StrideThreat,
)
from app.models.user import User
from app.services.ai_service import analyze_incident_with_ai
from app.services.stride_service import (
    STRIDE_CATEGORIES,
    generate_stride_threats_for_incident,
    run_safe_validation,
)

router = APIRouter(prefix="/api/ai", tags=["AI Analysis & STRIDE"])


def ai_to_dict(ai: AIAnalysisResult) -> dict:
    return {
        "id": ai.id,
        "incident_id": ai.incident_id,
        "what_happened": ai.what_happened,
        "why_suspicious": ai.why_suspicious,
        "security_impact": ai.security_impact,
        "severity_assessment": ai.severity_assessment,
        "investigation_guidance": ai.investigation_guidance,
        "recommended_actions": ai.recommended_actions,
        "risk_summary": ai.risk_summary,
        "mitigation_suggestions": ai.mitigation_suggestions,
        "model_used": ai.model_used,
        "tokens_used": ai.tokens_used,
        "analyzed_at": ai.analyzed_at.isoformat() if ai.analyzed_at else None,
    }


def threat_to_dict(t: StrideThreat) -> dict:
    return {
        "id": t.id,
        "threat_ref": t.threat_ref,
        "incident_id": t.incident_id,
        "incident_ref": t.incident.incident_ref if t.incident else None,
        "device_id": t.device_id,
        "camera_name": t.device.camera_name if t.device else None,
        "camera_ip": t.device.ip_address if t.device else None,
        "stride_category": t.stride_category,
        "affected_component": t.affected_component,
        "threat_description": t.threat_description,
        "evidence": t.evidence,
        "event_timestamp": t.event_timestamp.isoformat() if t.event_timestamp else None,
        "likelihood": t.likelihood,
        "impact": t.impact,
        "risk_score": t.risk_score,
        "severity": t.severity,
        "ai_analysis": t.ai_analysis,
        "recommended_mitigation": t.recommended_mitigation,
        "validation_status": t.validation_status,
        "is_simulated": bool(t.is_simulated),
        "created_at": t.created_at.isoformat() if t.created_at else None,
    }


def validation_to_dict(v: SecurityValidationResult) -> dict:
    return {
        "id": v.id,
        "device_id": v.device_id,
        "incident_id": v.incident_id,
        "check_name": v.check_name,
        "status": v.status,
        "details": v.details,
        "is_simulated": bool(v.is_simulated),
        "checked_at": v.checked_at.isoformat() if v.checked_at else None,
    }


@router.post("/analyze/{incident_id}")
async def analyze(
    incident_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    incident = db.query(SecurityIncident).filter(SecurityIncident.id == incident_id).first()
    if not incident:
        raise HTTPException(404, "Incident not found")
    result = await analyze_incident_with_ai(incident_id, db)
    threats = await generate_stride_threats_for_incident(incident_id, db)
    data = ai_to_dict(result)
    data["stride_threats"] = [threat_to_dict(t) for t in threats]
    return data


@router.get("/stride/threats")
def list_stride_threats(
    category: Optional[str] = None,
    incident_id: Optional[int] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    q = db.query(StrideThreat)
    if current_user.role != "central_authority_admin":
        owned_ids = [
            d.id for d in db.query(CCTVDevice).filter(CCTVDevice.owner_id == current_user.id).all()
        ]
        q = q.filter(StrideThreat.device_id.in_(owned_ids))
    if category:
        q = q.filter(StrideThreat.stride_category == category)
    if incident_id:
        q = q.filter(StrideThreat.incident_id == incident_id)

    threats = q.order_by(StrideThreat.created_at.desc()).limit(100).all()

    # Build 6-category overview
    sev_rank = {"critical": 4, "high": 3, "medium": 2, "low": 1}
    overview = []
    for cat in STRIDE_CATEGORIES:
        cat_items = [t for t in threats if t.stride_category == cat]
        highest = None
        if cat_items:
            highest = max(cat_items, key=lambda x: sev_rank.get(x.severity, 0)).severity
        overview.append({
            "category": cat,
            "count": len(cat_items),
            "highest_severity": highest,
        })

    return {
        "overview": overview,
        "threats": [threat_to_dict(t) for t in threats],
    }


@router.post("/stride/analyze/{incident_id}")
async def run_stride_for_incident(
    incident_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    incident = db.query(SecurityIncident).filter(SecurityIncident.id == incident_id).first()
    if not incident:
        raise HTTPException(404, "Incident not found")
    threats = await generate_stride_threats_for_incident(incident_id, db)
    return [threat_to_dict(t) for t in threats]


@router.post("/validation/{device_id}")
def validate_device(
    device_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    device = db.query(CCTVDevice).filter(CCTVDevice.id == device_id).first()
    if not device:
        raise HTTPException(404, "Device not found")
    if current_user.role != "central_authority_admin" and device.owner_id != current_user.id:
        raise HTTPException(403, "Access denied")
    results = run_safe_validation(device_id, db)
    return [validation_to_dict(r) for r in results]


@router.get("/validation/{device_id}")
def get_device_validation(
    device_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    device = db.query(CCTVDevice).filter(CCTVDevice.id == device_id).first()
    if not device:
        raise HTTPException(404, "Device not found")
    if current_user.role != "central_authority_admin" and device.owner_id != current_user.id:
        raise HTTPException(403, "Access denied")
    rows = (
        db.query(SecurityValidationResult)
        .filter(SecurityValidationResult.device_id == device_id)
        .order_by(SecurityValidationResult.id.asc())
        .all()
    )
    return [validation_to_dict(r) for r in rows]


@router.get("/{incident_id}")
def get_analysis(
    incident_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    ai = db.query(AIAnalysisResult).filter(AIAnalysisResult.incident_id == incident_id).first()
    if not ai:
        raise HTTPException(404, "No AI analysis found for this incident. Run analysis first.")
    return ai_to_dict(ai)


@router.get("")
def list_analyses(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    analyses = db.query(AIAnalysisResult).order_by(AIAnalysisResult.analyzed_at.desc()).limit(50).all()
    return [ai_to_dict(a) for a in analyses]
