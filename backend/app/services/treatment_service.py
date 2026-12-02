"""Human validation and Risk Treatment service."""
from datetime import datetime, timezone
from typing import Optional, Dict, Any, List
from sqlalchemy.orm import Session
from sqlalchemy import desc
from app.models.risk import Risk
from app.models.assessment import RiskAssessment, AIAssessment, HumanValidation
from app.models.treatment import RiskTreatment, TreatmentAction, TreatmentProgress
from app.services.risk_service import calculate_risk_score_and_level
from app.services.audit_service import record_audit_log


def validate_ai_assessment(
    db: Session,
    assessment_id: str,
    user_id: str,
    decision: str,  # APROBADA, MODIFICADA_Y_APROBADA, RECHAZADA, REEVALUACION_SOLICITADA (or legacy Aceptada/Modificada/etc)
    validated_probability: Optional[int] = None,
    validated_impact: Optional[int] = None,
    suggested_treatment: Optional[str] = None,
    modification_reason: Optional[str] = None,
    rejection_reason: Optional[str] = None,
    duration_seconds: int = 0
) -> HumanValidation:
    """
    Enforce Human-in-the-Loop validation (Module 6):
    - Never automatically approve AI proposals.
    - Full permanent audit history: no decision is ever removed.
    - Handles APROBADA, MODIFICADA_Y_APROBADA, RECHAZADA, REEVALUACION_SOLICITADA.
    - Deterministically calculates scores and levels.
    - Updates Risk and RiskAssessment statuses.
    """
    assessment = db.query(RiskAssessment).filter(RiskAssessment.id == assessment_id).first()
    if not assessment:
        raise ValueError("Evaluación de riesgo no encontrada.")

    ai_eval = assessment.ai_assessment
    if not ai_eval:
        raise ValueError("No existe una evaluación de IA previa para validar.")

    # Normalize decision
    decision_map = {
        "Aceptada": "APROBADA",
        "Modificada": "MODIFICADA_Y_APROBADA",
        "Rechazada": "RECHAZADA",
        "Re-evaluación": "REEVALUACION_SOLICITADA",
        "APROBADA": "APROBADA",
        "MODIFICADA_Y_APROBADA": "MODIFICADA_Y_APROBADA",
        "RECHAZADA": "RECHAZADA",
        "REEVALUACION_SOLICITADA": "REEVALUACION_SOLICITADA"
    }
    norm_decision = decision_map.get(decision, decision)

    prob = validated_probability if validated_probability is not None else ai_eval.estimated_probability
    impact = validated_impact if validated_impact is not None else ai_eval.estimated_impact
    treatment = suggested_treatment or ai_eval.suggested_treatment
    is_modified = False

    if norm_decision == "APROBADA":
        prob = ai_eval.estimated_probability
        impact = ai_eval.estimated_impact
        val_score = ai_eval.calculated_score
        val_level = ai_eval.risk_level
        assessment.status = "Aprobado"
        assessment.validation_status = "APROBADA"
        assessment.risk.status = "Validado por Humano"

    elif norm_decision == "MODIFICADA_Y_APROBADA":
        is_modified = True
        reason = (modification_reason or "").strip()
        if not reason:
            raise ValueError("La justificación es obligatoria cuando se modifican los valores propuestos por la IA.")
        val_score, val_level = calculate_risk_score_and_level(db, probability=prob, impact=impact)
        assessment.status = "Modificado y Aprobado"
        assessment.validation_status = "MODIFICADA_Y_APROBADA"
        assessment.risk.status = "Validado por Humano"

    elif norm_decision == "RECHAZADA":
        reason = (rejection_reason or modification_reason or "").strip()
        if not reason:
            raise ValueError("Debe ingresar obligatoriamente el motivo por el cual rechaza la evaluación.")
        val_score = ai_eval.calculated_score
        val_level = ai_eval.risk_level
        assessment.status = "Rechazado"
        assessment.validation_status = "RECHAZADA"
        assessment.risk.status = "Rechazado"

    elif norm_decision == "REEVALUACION_SOLICITADA":
        reason = (rejection_reason or modification_reason or "").strip()
        if not reason:
            raise ValueError("Debe ingresar obligatoriamente el motivo para solicitar una nueva reevaluación.")
        val_score = ai_eval.calculated_score
        val_level = ai_eval.risk_level
        assessment.status = "Re-evaluación Solicitada"
        assessment.validation_status = "REEVALUACION_SOLICITADA"
        assessment.risk.status = "Pendiente de Evaluación"

    else:
        raise ValueError(f"Estado de decisión no reconocido: {decision}")

    # Check if a validation record already exists for this assessment
    validation_record = db.query(HumanValidation).filter(HumanValidation.assessment_id == assessment.id).first()
    if validation_record:
        # Update existing record
        validation_record.decision = norm_decision
        validation_record.validated_probability = prob
        validation_record.validated_impact = impact
        validation_record.validated_score = val_score
        validation_record.validated_level = val_level
        validation_record.suggested_treatment = treatment
        validation_record.is_modified = is_modified
        validation_record.modification_reason = modification_reason if is_modified else None
        validation_record.rejection_reason = rejection_reason if norm_decision in ["RECHAZADA", "REEVALUACION_SOLICITADA"] else None
        validation_record.validated_by_id = user_id
        validation_record.validation_duration_seconds = duration_seconds
        validation_record.validated_at = datetime.now(timezone.utc)
    else:
        validation_record = HumanValidation(
            assessment_id=assessment.id,
            decision=norm_decision,
            validated_probability=prob,
            validated_impact=impact,
            validated_score=val_score,
            validated_level=val_level,
            suggested_treatment=treatment,
            is_modified=is_modified,
            modification_reason=modification_reason if is_modified else None,
            rejection_reason=rejection_reason if norm_decision in ["RECHAZADA", "REEVALUACION_SOLICITADA"] else None,
            validated_by_id=user_id,
            validation_duration_seconds=duration_seconds,
            rubric_version=ai_eval.rubric_version,
            model_version=ai_eval.model_name
        )
        db.add(validation_record)

    db.commit()
    db.refresh(validation_record)
    db.refresh(assessment)

    return validation_record


def update_residual_risk(
    db: Session,
    treatment_id: str,
    residual_probability: int,
    residual_impact: int,
    justification: str
) -> RiskTreatment:
    """Evaluate and persist residual risk after control application."""
    treatment = db.query(RiskTreatment).filter(RiskTreatment.id == treatment_id).first()
    if not treatment:
        raise ValueError("Tratamiento no encontrado.")

    res_score, res_level = calculate_risk_score_and_level(
        db,
        probability=residual_probability,
        impact=residual_impact
    )

    treatment.residual_probability = residual_probability
    treatment.residual_impact = residual_impact
    treatment.residual_score = res_score
    treatment.residual_level = res_level
    treatment.residual_justification = justification
    treatment.updated_at = datetime.now(timezone.utc)

    db.commit()
    db.refresh(treatment)
    return treatment
