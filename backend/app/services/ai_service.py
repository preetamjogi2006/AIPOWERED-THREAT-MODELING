"""
AI Threat Analysis Service using OpenAI API.
"""
import logging
import json
from datetime import datetime
from sqlalchemy.orm import Session
from app.core.config import get_settings
from app.models.security import SecurityIncident, AIAnalysisResult

logger = logging.getLogger(__name__)
settings = get_settings()


def build_incident_context(incident: SecurityIncident, db: Session) -> str:
    """Build structured context from incident data for AI analysis."""
    device = incident.device
    evidence_items = [
        f"- {ev.evidence_type}: {ev.description}"
        for ev in incident.evidence
    ]
    evidence_text = "\n".join(evidence_items) if evidence_items else "No detailed evidence records."

    sim_note = "[NOTE: This is a SIMULATED event for demonstration purposes]" if incident.is_simulated else ""

    return f"""
{sim_note}

SECURITY INCIDENT DETAILS
==========================
Incident Reference: {incident.incident_ref}
Detection Time: {incident.detected_at.isoformat() if incident.detected_at else "Unknown"}
Severity: {incident.severity.upper()}
Confidence: {incident.confidence}%
Event Category: {incident.event_category}
Detection Method: {incident.detection_method}
Status: {incident.status}

CAMERA INFORMATION
==================
Camera Name: {device.camera_name if device else "Unknown"}
Camera IP: {device.ip_address if device else "Unknown"}
Manufacturer: {device.manufacturer if device else "Unknown"}
Model: {device.model if device else "Unknown"}
Installation Location: {device.installation_location if device else "Unknown"}
Camera Type: {device.camera_type if device else "Unknown"}
Monitoring Status: {device.monitoring_status if device else "Unknown"}

INCIDENT DETAILS
================
Source IP (attacker/suspicious): {incident.source_ip or "Not identified"}
Incident Description: {incident.description}

EVIDENCE COLLECTED
==================
{evidence_text}
""".strip()


async def analyze_incident_with_ai(incident_id: int, db: Session) -> AIAnalysisResult:
    """
    Send incident details to OpenAI and store the structured analysis.
    Never fabricates attack evidence — only uses confirmed collected data.
    """
    incident = db.query(SecurityIncident).filter(SecurityIncident.id == incident_id).first()
    if not incident:
        raise ValueError(f"Incident {incident_id} not found")

    # Return existing analysis if present
    existing = db.query(AIAnalysisResult).filter(AIAnalysisResult.incident_id == incident_id).first()
    if existing:
        return existing

    if not settings.OPENAI_API_KEY:
        # Return placeholder when no API key configured
        result = AIAnalysisResult(
            incident_id=incident_id,
            what_happened="OpenAI API key not configured. Please set OPENAI_API_KEY in .env.",
            why_suspicious="N/A",
            security_impact="N/A",
            severity_assessment=incident.severity.upper(),
            investigation_guidance="Configure OpenAI API key to enable AI analysis.",
            recommended_actions=incident.recommended_action,
            risk_summary="AI analysis unavailable.",
            mitigation_suggestions="Set OPENAI_API_KEY in backend .env file.",
            model_used="none",
            tokens_used=0,
        )
        db.add(result)
        db.commit()
        db.refresh(result)
        return result

    context = build_incident_context(incident, db)
    sim_note = "Note: This incident is marked as SIMULATED (demonstration mode). " if incident.is_simulated else ""

    prompt = f"""You are a cybersecurity expert analyzing a CCTV security incident.
{sim_note}
Analyze ONLY the information provided below. Do NOT invent source IPs, attack evidence, or successful intrusions not present in the data.

{context}

Provide your analysis as a JSON object with EXACTLY these keys:
{{
  "what_happened": "Clear explanation of what the collected data shows happened",
  "why_suspicious": "Why this activity pattern is considered suspicious",
  "security_impact": "Potential security impact on the camera and network",
  "severity_assessment": "Your assessment of severity and why",
  "investigation_guidance": "Specific steps the authority should take to investigate",
  "recommended_actions": "Concrete security actions to take now",
  "risk_summary": "Brief risk summary (2-3 sentences)",
  "mitigation_suggestions": "Long-term mitigation measures"
}}

Base your analysis strictly on the incident data provided. Do not speculate beyond the evidence."""

    try:
        from openai import OpenAI
        client = OpenAI(api_key=settings.OPENAI_API_KEY)

        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": "You are a professional cybersecurity analyst specializing in CCTV and IoT security."},
                {"role": "user", "content": prompt},
            ],
            temperature=0.3,
            max_tokens=1500,
            response_format={"type": "json_object"},
        )

        raw = response.choices[0].message.content
        data = json.loads(raw)
        tokens = response.usage.total_tokens

        result = AIAnalysisResult(
            incident_id=incident_id,
            what_happened=data.get("what_happened", ""),
            why_suspicious=data.get("why_suspicious", ""),
            security_impact=data.get("security_impact", ""),
            severity_assessment=data.get("severity_assessment", ""),
            investigation_guidance=data.get("investigation_guidance", ""),
            recommended_actions=data.get("recommended_actions", ""),
            risk_summary=data.get("risk_summary", ""),
            mitigation_suggestions=data.get("mitigation_suggestions", ""),
            raw_response=raw,
            model_used="gpt-4o-mini",
            tokens_used=tokens,
        )
        db.add(result)
        db.commit()
        db.refresh(result)
        logger.info(f"AI analysis complete for incident {incident.incident_ref} ({tokens} tokens)")
        return result

    except Exception as e:
        logger.error(f"AI analysis failed: {e}")
        result = AIAnalysisResult(
            incident_id=incident_id,
            what_happened=f"AI analysis failed: {str(e)}",
            why_suspicious="See incident description.",
            security_impact="Unable to assess via AI.",
            severity_assessment=incident.severity.upper(),
            investigation_guidance=incident.recommended_action,
            recommended_actions=incident.recommended_action,
            risk_summary="AI analysis unavailable.",
            mitigation_suggestions="Contact your security team.",
            model_used="error",
            tokens_used=0,
        )
        db.add(result)
        db.commit()
        db.refresh(result)
        return result
