"""
PDF Report Generation using ReportLab.
Generates professional security incident reports.
"""
import os
import uuid
from datetime import datetime
from pathlib import Path
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch, cm
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
    HRFlowable, KeepTogether
)
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
from sqlalchemy.orm import Session
from app.models.security import (
    AIAnalysisResult,
    SecurityIncident,
    SecurityReport,
    SecurityValidationResult,
    StrideThreat,
)
from app.models.user import User
from app.core.config import get_settings

settings = get_settings()


DARK_BG = colors.HexColor("#0f172a")
NAVY = colors.HexColor("#1e293b")
CYAN = colors.HexColor("#06b6d4")
WHITE = colors.HexColor("#f8fafc")
GRAY = colors.HexColor("#94a3b8")
RED = colors.HexColor("#dc2626")
ORANGE = colors.HexColor("#ea580c")
YELLOW = colors.HexColor("#ca8a04")
GREEN = colors.HexColor("#16a34a")


def _severity_color(severity: str) -> colors.Color:
    return {"critical": RED, "high": ORANGE, "medium": YELLOW, "low": GREEN}.get(severity, GRAY)


def generate_report(incident_id: int, generated_by: int, investigation_status: str, db: Session) -> SecurityReport:
    incident = db.query(SecurityIncident).filter(SecurityIncident.id == incident_id).first()
    if not incident:
        raise ValueError(f"Incident {incident_id} not found")

    ai = db.query(AIAnalysisResult).filter(AIAnalysisResult.incident_id == incident_id).first()
    stride_threats = db.query(StrideThreat).filter(StrideThreat.incident_id == incident_id).all()
    validations = []
    if incident.device_id:
        validations = (
            db.query(SecurityValidationResult)
            .filter(SecurityValidationResult.device_id == incident.device_id)
            .order_by(SecurityValidationResult.id.asc())
            .all()
        )
    user = db.query(User).filter(User.id == generated_by).first()

    report_ref = f"RPT-{datetime.utcnow().strftime('%Y%m%d%H%M%S')}-{str(uuid.uuid4())[:4].upper()}"

    reports_dir = Path(settings.REPORTS_DIR)
    reports_dir.mkdir(parents=True, exist_ok=True)
    filename = f"{report_ref}.pdf"
    filepath = reports_dir / filename

    _build_pdf(
        str(filepath),
        incident,
        ai,
        user,
        report_ref,
        investigation_status,
        stride_threats=stride_threats,
        validations=validations,
    )

    file_size = filepath.stat().st_size if filepath.exists() else 0

    report = SecurityReport(
        report_ref=report_ref,
        incident_id=incident_id,
        generated_by=generated_by,
        file_path=str(filepath),
        file_size_bytes=file_size,
        investigation_status=investigation_status,
    )
    db.add(report)
    db.commit()
    db.refresh(report)
    return report


def _build_pdf(filepath: str, incident: SecurityIncident, ai: AIAnalysisResult,
               user: User, report_ref: str, investigation_status: str,
               stride_threats=None, validations=None):
    doc = SimpleDocTemplate(
        filepath,
        pagesize=A4,
        rightMargin=1.5 * cm,
        leftMargin=1.5 * cm,
        topMargin=1.5 * cm,
        bottomMargin=1.5 * cm,
    )

    styles = getSampleStyleSheet()
    h1 = ParagraphStyle("H1", fontSize=20, textColor=CYAN, spaceAfter=6, fontName="Helvetica-Bold", alignment=TA_CENTER)
    h2 = ParagraphStyle("H2", fontSize=13, textColor=CYAN, spaceAfter=4, spaceBefore=12, fontName="Helvetica-Bold")
    h3 = ParagraphStyle("H3", fontSize=11, textColor=WHITE, spaceAfter=3, spaceBefore=8, fontName="Helvetica-Bold")
    body = ParagraphStyle("Body", fontSize=9, textColor=colors.HexColor("#cbd5e1"), spaceAfter=4, fontName="Helvetica", leading=14)
    label = ParagraphStyle("Label", fontSize=8, textColor=GRAY, spaceAfter=2, fontName="Helvetica")
    center = ParagraphStyle("Center", fontSize=9, textColor=GRAY, alignment=TA_CENTER)

    story = []
    device = incident.device

    # Header
    story.append(Spacer(1, 0.3 * inch))
    story.append(Paragraph("SecuraEmbed", h1))
    story.append(Paragraph("AI-Powered CCTV Security Monitoring System", center))
    story.append(Spacer(1, 0.1 * inch))
    story.append(HRFlowable(width="100%", thickness=1, color=CYAN, spaceAfter=10))
    story.append(Paragraph("SECURITY INCIDENT REPORT", ParagraphStyle("Title", fontSize=16, textColor=WHITE, alignment=TA_CENTER, fontName="Helvetica-Bold", spaceAfter=4)))
    if incident.is_simulated:
        story.append(Paragraph("⚠ DEMONSTRATION MODE — SIMULATED EVENT", ParagraphStyle("Sim", fontSize=11, textColor=ORANGE, alignment=TA_CENTER, fontName="Helvetica-Bold", spaceAfter=4)))
    story.append(HRFlowable(width="100%", thickness=1, color=colors.HexColor("#334155"), spaceAfter=16))

    # Report metadata table
    sev_color = _severity_color(incident.severity)
    meta_data = [
        ["Report Reference", report_ref, "Generated At", datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S UTC")],
        ["Incident Reference", incident.incident_ref, "Generated By", user.full_name if user else "Unknown"],
        ["Investigation Status", investigation_status, "Confidence", f"{incident.confidence}%"],
    ]
    meta_table = Table(meta_data, colWidths=[3.5 * cm, 7 * cm, 3.5 * cm, 5 * cm])
    meta_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), NAVY),
        ("TEXTCOLOR", (0, 0), (0, -1), GRAY),
        ("TEXTCOLOR", (2, 0), (2, -1), GRAY),
        ("TEXTCOLOR", (1, 0), (1, -1), WHITE),
        ("TEXTCOLOR", (3, 0), (3, -1), WHITE),
        ("FONTSIZE", (0, 0), (-1, -1), 8),
        ("PADDING", (0, 0), (-1, -1), 6),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#334155")),
    ]))
    story.append(meta_table)
    story.append(Spacer(1, 0.2 * inch))

    # Severity banner
    sev_text = f"SEVERITY: {incident.severity.upper()}"
    story.append(Table([[sev_text]], colWidths=[19 * cm]))
    story[-1].setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), sev_color),
        ("TEXTCOLOR", (0, 0), (-1, -1), WHITE),
        ("FONTNAME", (0, 0), (-1, -1), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 14),
        ("ALIGN", (0, 0), (-1, -1), "CENTER"),
        ("PADDING", (0, 0), (-1, -1), 8),
    ]))
    story.append(Spacer(1, 0.15 * inch))

    # Section: Camera Information
    story.append(Paragraph("1. CCTV CAMERA INFORMATION", h2))
    if device:
        cam_data = [
            ["Camera Name", device.camera_name or "N/A"],
            ["Manufacturer", device.manufacturer or "N/A"],
            ["Model", device.model or "N/A"],
            ["Camera IP Address", device.ip_address or "N/A"],
            ["Installation Location", device.installation_location or "N/A"],
            ["Camera Type", (device.camera_type or "N/A").title()],
            ["Connection Type", (device.connection_type or "N/A").title()],
            ["Monitoring Status", (device.monitoring_status or "N/A").title()],
        ]
    else:
        cam_data = [["Camera", "Device not found in database"]]

    kv_table_style = TableStyle([
        ("BACKGROUND", (0, 0), (0, -1), NAVY),
        ("BACKGROUND", (1, 0), (1, -1), colors.HexColor("#0f172a")),
        ("TEXTCOLOR", (0, 0), (0, -1), GRAY),
        ("TEXTCOLOR", (1, 0), (1, -1), WHITE),
        ("FONTSIZE", (0, 0), (-1, -1), 9),
        ("PADDING", (0, 0), (-1, -1), 6),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#334155")),
    ])
    cam_table = Table(cam_data, colWidths=[5 * cm, 14 * cm])
    cam_table.setStyle(kv_table_style)
    story.append(cam_table)
    story.append(Spacer(1, 0.15 * inch))

    # Section: Incident Details
    story.append(Paragraph("2. SUSPICIOUS EVENT DETAILS", h2))
    inc_data = [
        ["Incident ID", str(incident.id)],
        ["Event Category", incident.event_category],
        ["Source IP Address", incident.source_ip or "Not identified"],
        ["Detection Method", incident.detection_method.replace("_", " ").title()],
        ["Detection Time", incident.detected_at.strftime("%Y-%m-%d %H:%M:%S UTC") if incident.detected_at else "N/A"],
        ["Confidence", f"{incident.confidence}%"],
        ["Status", incident.status.replace("_", " ").title()],
    ]
    inc_table = Table(inc_data, colWidths=[5 * cm, 14 * cm])
    inc_table.setStyle(kv_table_style)
    story.append(inc_table)
    story.append(Spacer(1, 0.1 * inch))

    story.append(Paragraph("Incident Description:", h3))
    story.append(Paragraph(incident.description or "No description available.", body))
    story.append(Spacer(1, 0.1 * inch))

    # Section: Evidence
    story.append(Paragraph("3. EVIDENCE", h2))
    if incident.evidence:
        for ev in incident.evidence:
            story.append(Paragraph(f"• [{ev.evidence_type or 'evidence'}] {ev.description or ''}", body))
    else:
        story.append(Paragraph("No detailed evidence records.", body))
    story.append(Spacer(1, 0.15 * inch))

    # Section: AI Threat Analysis
    story.append(Paragraph("4. AI THREAT ANALYSIS", h2))
    if ai:
        ai_sections = [
            ("What Happened", ai.what_happened),
            ("Why Suspicious", ai.why_suspicious),
            ("Security Impact", ai.security_impact),
            ("Severity Assessment", ai.severity_assessment),
            ("Risk Summary", ai.risk_summary),
            ("Investigation Guidance", ai.investigation_guidance),
            ("Recommended Actions", ai.recommended_actions),
            ("Mitigation Suggestions", ai.mitigation_suggestions),
        ]
        for title, content in ai_sections:
            if content:
                story.append(Paragraph(f"{title}:", h3))
                story.append(Paragraph(content, body))
        if ai.model_used:
            story.append(Paragraph(f"Analysis model: {ai.model_used} | Tokens: {ai.tokens_used}", label))
    else:
        story.append(Paragraph("AI analysis has not been performed for this incident.", body))
    story.append(Spacer(1, 0.15 * inch))

    # Section: Recommended Actions
    story.append(Paragraph("5. RECOMMENDED SECURITY ACTIONS", h2))
    story.append(Paragraph(incident.recommended_action or "Review the incident and take appropriate action.", body))
    story.append(Spacer(1, 0.15 * inch))

    # Section: STRIDE Threat Modeling
    story.append(Paragraph("6. STRIDE THREAT MODELING", h2))
    if stride_threats:
        for t in stride_threats:
            sim_tag = " [SIMULATED]" if t.is_simulated else ""
            story.append(Paragraph(
                f"{t.threat_ref} — {t.stride_category}{sim_tag} | Risk: {t.risk_score}/25 ({t.severity.upper()})",
                h3,
            ))
            t_data = [
                ["Affected Component", Paragraph(t.affected_component or "N/A", body)],
                ["Likelihood x Impact", f"{t.likelihood} x {t.impact} = {t.risk_score} ({t.severity.upper()})"],
                ["Validation Status", t.validation_status or "Not Tested"],
                ["Threat Description", Paragraph(t.threat_description or "N/A", body)],
                ["Supporting Evidence", Paragraph(t.evidence or "N/A", body)],
                ["AI Explanation", Paragraph(t.ai_analysis or "N/A", body)],
                ["Recommended Mitigation", Paragraph(t.recommended_mitigation or "N/A", body)],
            ]
            t_table = Table(t_data, colWidths=[4.5 * cm, 14.5 * cm])
            t_table.setStyle(kv_table_style)
            story.append(t_table)
            story.append(Spacer(1, 0.1 * inch))
    else:
        story.append(Paragraph("No STRIDE threat classification has been generated for this incident yet.", body))
    story.append(Spacer(1, 0.15 * inch))

    # Section: Safe Security Validation Results
    story.append(Paragraph("7. SAFE SECURITY VALIDATION RESULTS", h2))
    if validations:
        val_rows = [["Security Check", "Status", "Details"]]
        for v in validations:
            val_rows.append([v.check_name, v.status, v.details or ""])
        val_table = Table(val_rows, colWidths=[4.5 * cm, 3 * cm, 11.5 * cm])
        val_table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), NAVY),
            ("TEXTCOLOR", (0, 0), (-1, 0), CYAN),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("BACKGROUND", (0, 1), (-1, -1), colors.HexColor("#0f172a")),
            ("TEXTCOLOR", (0, 1), (-1, -1), WHITE),
            ("FONTSIZE", (0, 0), (-1, -1), 8),
            ("PADDING", (0, 0), (-1, -1), 6),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#334155")),
        ]))
        story.append(val_table)
    else:
        story.append(Paragraph("Security validation checks have not been executed for this CCTV device yet.", body))
    story.append(Spacer(1, 0.15 * inch))

    # Footer
    story.append(HRFlowable(width="100%", thickness=0.5, color=colors.HexColor("#334155"), spaceAfter=8))
    story.append(Paragraph(f"This report was generated by SecuraEmbed on {datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S')} UTC.", center))
    story.append(Paragraph("CONFIDENTIAL — Authorized Personnel Only", ParagraphStyle("Footer", fontSize=8, textColor=RED, alignment=TA_CENTER, fontName="Helvetica-Bold")))

    doc.build(story)
