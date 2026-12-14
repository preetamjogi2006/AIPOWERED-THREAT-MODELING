"""Security Reports routes."""
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional
from pathlib import Path
from app.core.database import get_db
from app.core.security import get_current_user, require_admin
from app.models.security import SecurityReport
from app.models.user import User
from app.services.report_service import generate_report

router = APIRouter(prefix="/api/reports", tags=["Reports"])


class ReportRequest(BaseModel):
    incident_id: int
    investigation_status: str = "Under Review"


def report_to_dict(r: SecurityReport) -> dict:
    return {
        "id": r.id,
        "report_ref": r.report_ref,
        "incident_id": r.incident_id,
        "incident_ref": r.incident.incident_ref if r.incident else None,
        "generated_by": r.generated_by,
        "generated_by_name": r.generated_by_user.full_name if r.generated_by_user else None,
        "file_path": r.file_path,
        "file_size_bytes": r.file_size_bytes,
        "investigation_status": r.investigation_status,
        "generated_at": r.generated_at.isoformat() if r.generated_at else None,
    }


@router.post("")
def create_report(
    req: ReportRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin)
):
    report = generate_report(req.incident_id, current_user.id, req.investigation_status, db)
    return report_to_dict(report)


@router.get("")
def list_reports(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    if current_user.role == "central_authority_admin":
        reports = db.query(SecurityReport).order_by(SecurityReport.generated_at.desc()).all()
    else:
        reports = db.query(SecurityReport).filter(
            SecurityReport.generated_by == current_user.id
        ).order_by(SecurityReport.generated_at.desc()).all()
    return [report_to_dict(r) for r in reports]


@router.get("/{report_id}/download")
def download_report(
    report_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    report = db.query(SecurityReport).filter(SecurityReport.id == report_id).first()
    if not report:
        raise HTTPException(404, "Report not found")
    if current_user.role != "central_authority_admin" and report.generated_by != current_user.id:
        raise HTTPException(403, "Access denied")
    if not report.file_path or not Path(report.file_path).exists():
        raise HTTPException(404, "Report file not found on server")
    return FileResponse(
        path=report.file_path,
        media_type="application/pdf",
        filename=f"{report.report_ref}.pdf",
    )
