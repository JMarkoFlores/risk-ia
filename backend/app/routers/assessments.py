"""AI Risk Assessment and Human-in-the-Loop Validation API router (Modules 5 & 6)."""
from typing import List, Optional
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, status, Request, Query
from sqlalchemy.orm import Session
from sqlalchemy import desc, or_, and_

from app.database import get_db
from app.models.risk import Risk
from app.models.user import User
from app.models.assessment import RiskAssessment, AIAssessment, HumanValidation, RiskRubric
from app.schemas.assessment import (
    AIAssessmentResponse, AIAssessmentListItemResponse, AIAssessmentDetailedModalResponse,
    HumanValidationCreate, HumanValidationResponse, ValidationListItemResponse,
    RiskAssessmentDetailResponse, RubricResponse, AIStatusResponse,
    ScientificValidationMetricsResponse
)
from app.dependencies import get_current_user, require_role, get_client_ip
from app.services.ai_service import evaluate_risk_ai, check_ai_system_status
from app.services.h5_inference_service import get_h5_model_status, load_h5_model
from app.services.treatment_service import validate_ai_assessment
from app.services.audit_service import record_audit_log
from app.services.webhook_service import trigger_n8n_webhook

router = APIRouter(prefix="/assessments", tags=["Evaluación IA y Validación Humana"])

VALIDATORS = ["Administrador", "Gestor de riesgos", "Analista de ciberseguridad"]


# ============================================================================
# 1. AI STATUS & SYSTEM VERIFICATION
# ============================================================================

@router.get("/ai-status", response_model=AIStatusResponse)
async def get_ai_status(current_user: User = Depends(get_current_user)):
    """
    Module 5: Real-time verification of AI inference availability.
    Strictly verifies operational status — never shows 'Connected' without real confirmation.
    """
    info = await check_ai_system_status()
    return AIStatusResponse(**info)


@router.get("/h5-status")
async def get_h5_status():
    """Verifica el estado del archivo .h5 exportado por el Motor Flask + Streamlit."""
    return await get_h5_model_status()


@router.post("/h5-reload")
async def reload_h5_artifact():
    """Recarga en caliente el modelo .h5 desde el volumen compartido /app/models."""
    loaded = load_h5_model(force_reload=True)
    status_info = await get_h5_model_status()
    return {
        "reloaded": loaded,
        "status": status_info,
    }


# ============================================================================
# 2. AI ASSESSMENTS (MODULE 5 CENTRALIZED VIEW)
# ============================================================================

@router.get("/ai-list", response_model=List[AIAssessmentListItemResponse])
def get_ai_assessments_list(
    search: Optional[str] = None,
    risk_level: Optional[str] = None,
    inference_status: Optional[str] = None,
    validation_status: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Module 5: Centralized view of all risk evaluations assisted by AI.
    Lists risks alongside their latest AI assessment cycle, status and scores.
    """
    risks_query = db.query(Risk).filter(Risk.is_deleted == None)
    if search:
        search_filter = or_(
            Risk.code.ilike(f"%{search}%"),
            Risk.name.ilike(f"%{search}%"),
            Risk.department.ilike(f"%{search}%")
        )
        risks_query = risks_query.filter(search_filter)

    risks = risks_query.order_by(desc(Risk.created_at)).all()
    results = []

    for r in risks:
        # Find latest assessment
        latest_assessment = (
            db.query(RiskAssessment)
            .filter(RiskAssessment.risk_id == r.id)
            .order_by(desc(RiskAssessment.assessment_cycle))
            .first()
        )

        if latest_assessment and latest_assessment.ai_assessment:
            ai = latest_assessment.ai_assessment
            item = AIAssessmentListItemResponse(
                assessment_id=latest_assessment.id,
                risk_id=r.id,
                risk_code=r.code,
                risk_name=r.name,
                asset_name=r.asset.name if r.asset else "N/A",
                asset_classification=r.asset.classification if r.asset else "Uso Interno",
                evaluation_date=ai.created_at,
                model_name=ai.model_name,
                provider_type=ai.provider_type or "mock",
                estimated_probability=ai.estimated_probability,
                estimated_impact=ai.estimated_impact,
                calculated_score=ai.calculated_score,
                risk_level=ai.risk_level,
                inference_status=latest_assessment.inference_status or "Completado",
                validation_status=latest_assessment.validation_status or "PENDIENTE",
                assessment_cycle=latest_assessment.assessment_cycle,
                is_demo_mode=ai.is_demo_mode or False,
                confidence_score=ai.confidence_score,
                suggested_treatment=ai.suggested_treatment
            )
        else:
            item = AIAssessmentListItemResponse(
                assessment_id="",
                risk_id=r.id,
                risk_code=r.code,
                risk_name=r.name,
                asset_name=r.asset.name if r.asset else "N/A",
                asset_classification=r.asset.classification if r.asset else "Uso Interno",
                evaluation_date=None,
                model_name="Sin evaluar",
                provider_type="ninguno",
                estimated_probability=None,
                estimated_impact=None,
                calculated_score=None,
                risk_level=None,
                inference_status="No evaluado",
                validation_status="PENDIENTE",
                assessment_cycle=0,
                is_demo_mode=False,
                confidence_score=None,
                suggested_treatment=None
            )

        # Filters
        if risk_level and item.risk_level != risk_level:
            continue
        if inference_status and item.inference_status != inference_status:
            continue
        if validation_status and item.validation_status != validation_status:
            continue

        results.append(item)

    return results


@router.get("/{assessment_id}/details", response_model=AIAssessmentDetailedModalResponse)
def get_assessment_full_details(
    assessment_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Module 5 & 6: Retrieve complete risk, AI evaluation, and technical metadata.
    """
    assessment = db.query(RiskAssessment).filter(RiskAssessment.id == assessment_id).first()
    if not assessment or not assessment.ai_assessment:
        raise HTTPException(status_code=404, detail="Evaluación de IA no encontrada.")

    ai = assessment.ai_assessment
    risk = assessment.risk
    asset = risk.asset

    return AIAssessmentDetailedModalResponse(
        risk_id=risk.id,
        risk_code=risk.code,
        risk_name=risk.name,
        asset_name=asset.name if asset else "N/A",
        asset_classification=asset.classification if asset else "Uso Interno",
        cia_ratings={
            "confidentiality": asset.confidentiality if asset else 3,
            "integrity": asset.integrity if asset else 3,
            "availability": asset.availability if asset else 3
        },
        threat_name=risk.threat.name if risk.threat else "N/A",
        threat_source=risk.threat.source_type if risk.threat else "Humana / Externa",
        vulnerability_name=risk.vulnerability.name if risk.vulnerability else "N/A",
        vulnerability_severity=risk.vulnerability.severity_level if risk.vulnerability else "Media",
        scenario=risk.scenario,
        consequences=risk.consequences,
        existing_controls=risk.existing_controls,
        assessment_id=assessment.id,
        assessment_cycle=assessment.assessment_cycle,
        estimated_probability=ai.estimated_probability,
        estimated_impact=ai.estimated_impact,
        calculated_score=ai.calculated_score,
        risk_level=ai.risk_level,
        confidence_score=ai.confidence_score,
        uncertainty_flag=ai.uncertainty_flag or False,
        justification=ai.justification,
        factors_considered=ai.factors_json or [],
        evidences_considered=ai.evidences_considered or [],
        suggested_treatment=ai.suggested_treatment,
        recommended_controls=ai.recommended_controls or [],
        model_name=ai.model_name,
        provider_type=ai.provider_type or "mock",
        execution_id=ai.execution_id or assessment.execution_id or "N/A",
        prompt_version=ai.prompt_version,
        rubric_version=ai.rubric_version,
        evaluation_duration_ms=ai.evaluation_duration_ms or 0,
        created_at=ai.created_at,
        is_demo_mode=ai.is_demo_mode or False,
        inference_status=assessment.inference_status or "Completado",
        validation_status=assessment.validation_status or "PENDIENTE"
    )


# ============================================================================
# 3. UNIFIED EVALUATION ENDPOINT (USED BY BOTH RISK REGISTRY & MODULE 5)
# ============================================================================

@router.post("/evaluate-ai/{risk_id}", response_model=AIAssessmentResponse)
async def run_ai_evaluation(
    risk_id: str,
    request: Request,
    provider: Optional[str] = Query(None, description="Opcional: auto, h5_model, heuristic"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Module 5: Trigger AI risk assessment pipeline.
    Shared by both the 'Evaluar con IA' button in Risk Detail/List and Module 5.
    """
    try:
        ai_record = await evaluate_risk_ai(
            db,
            risk_id,
            user_id=current_user.id,
            client_ip=get_client_ip(request),
            provider_override=provider,
        )
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error en el motor de IA: {str(e)}")

    return AIAssessmentResponse.model_validate(ai_record)


# ============================================================================
# 4. HUMAN VALIDATION (MODULE 6: PENDING & HISTORY)
# ============================================================================

@router.post("/start-review/{assessment_id}")
def start_review_assessment(
    assessment_id: str,
    request: Request,
    db: Session = Depends(get_db),
    validator: User = Depends(require_role(VALIDATORS))
):
    """Mark assessment as currently under human review (EN_REVISION)."""
    assessment = db.query(RiskAssessment).filter(RiskAssessment.id == assessment_id).first()
    if not assessment:
        raise HTTPException(status_code=404, detail="Evaluación no encontrada.")

    assessment.validation_status = "EN_REVISION"
    assessment.review_started_at = datetime.now(timezone.utc)
    assessment.reviewer_id = validator.id
    db.commit()

    record_audit_log(
        db, module="Validación Humana", action="START_HUMAN_REVIEW",
        username=validator.username, user_id=validator.id,
        entity_name="RiskAssessment", entity_id=assessment_id, ip_address=get_client_ip(request),
        details={"risk_id": assessment.risk_id, "cycle": assessment.assessment_cycle}
    )
    return {"message": "Revisión iniciada formalmente.", "validation_status": "EN_REVISION"}


@router.post("/validate/{assessment_id}", response_model=HumanValidationResponse)
async def submit_human_validation(
    assessment_id: str,
    val_in: HumanValidationCreate,
    request: Request,
    db: Session = Depends(get_db),
    validator: User = Depends(require_role(VALIDATORS))
):
    """
    Module 6: Human validation of AI proposals.
    Authorized users may Approve, Modify & Approve, Reject, or Request Re-evaluation.
    Enforces justification when modified or rejected.
    """
    try:
        val_record = validate_ai_assessment(
            db,
            assessment_id=assessment_id,
            user_id=validator.id,
            decision=val_in.decision,
            validated_probability=val_in.validated_probability,
            validated_impact=val_in.validated_impact,
            suggested_treatment=val_in.suggested_treatment,
            modification_reason=val_in.modification_reason,
            rejection_reason=val_in.rejection_reason,
            duration_seconds=val_in.duration_seconds or 0
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    # Audit Log
    record_audit_log(
        db, module="Validación Humana", action=f"HUMAN_VALIDATION_{val_record.decision}",
        username=validator.username, user_id=validator.id,
        entity_name="HumanValidation", entity_id=val_record.id, ip_address=get_client_ip(request),
        details={
            "assessment_id": assessment_id,
            "decision": val_record.decision,
            "score": val_record.validated_score,
            "level": val_record.validated_level,
            "modified": val_record.is_modified,
            "reason": val_record.modification_reason or val_record.rejection_reason
        }
    )

    # Dispatched n8n events based on decision
    risk = val_record.assessment.risk
    event_payload = {
        "assessment_id": assessment_id,
        "risk_id": risk.id,
        "risk_code": risk.code,
        "decision": val_record.decision,
        "validated_score": val_record.validated_score,
        "validated_level": val_record.validated_level,
        "validator": validator.full_name,
        "reason": val_record.modification_reason or val_record.rejection_reason
    }

    if val_record.decision == "APROBADA":
        await trigger_n8n_webhook("risk.validation_approved", event_payload, db=db)
        if val_record.validated_score >= 17:
            await trigger_n8n_webhook("CRITICAL_RISK_ALERT", {
                "risk_id": risk.id,
                "risk_code": risk.code,
                "score": val_record.validated_score,
                "level": val_record.validated_level,
                "justification": f"Riesgo crítico validado y aprobado formalmente por {validator.full_name}."
            }, db=db)
    elif val_record.decision == "MODIFICADA_Y_APROBADA":
        await trigger_n8n_webhook("risk.validation_modified", event_payload, db=db)
        if val_record.validated_score >= 17:
            await trigger_n8n_webhook("CRITICAL_RISK_ALERT", {
                "risk_id": risk.id,
                "risk_code": risk.code,
                "score": val_record.validated_score,
                "level": val_record.validated_level,
                "justification": f"Riesgo crítico modificado y aprobado por {validator.full_name}: {val_record.modification_reason}"
            }, db=db)
    elif val_record.decision == "RECHAZADA":
        await trigger_n8n_webhook("risk.validation_rejected", event_payload, db=db)
    elif val_record.decision == "REEVALUACION_SOLICITADA":
        await trigger_n8n_webhook("risk.reevaluation_requested", event_payload, db=db)

    resp = HumanValidationResponse.model_validate(val_record)
    resp.validator_name = validator.full_name
    return resp


@router.get("/validations/pending", response_model=List[ValidationListItemResponse])
def get_pending_validations(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Module 6 Tab 1: List only evaluations pending human action (PENDIENTE, EN_REVISION, REEVALUACION_SOLICITADA).
    """
    pending_statuses = ["PENDIENTE", "EN_REVISION", "REEVALUACION_SOLICITADA", "Pendiente Validación Humana", "Re-evaluación Solicitada"]
    assessments = (
        db.query(RiskAssessment)
        .join(Risk, RiskAssessment.risk_id == Risk.id)
        .filter(Risk.is_deleted == None)
        .filter(or_(
            RiskAssessment.validation_status.in_(pending_statuses),
            RiskAssessment.status.in_(["Pendiente Validación Humana", "Re-evaluación Solicitada"])
        ))
        .order_by(desc(RiskAssessment.created_at))
        .all()
    )

    results = []
    for a in assessments:
        ai = a.ai_assessment
        hv = a.human_validation
        results.append(ValidationListItemResponse(
            assessment_id=a.id,
            risk_id=a.risk.id,
            risk_code=a.risk.code,
            risk_name=a.risk.name,
            ai_evaluation_date=ai.created_at if ai else a.created_at,
            ai_score=ai.calculated_score if ai else None,
            ai_level=ai.risk_level if ai else None,
            ai_probability=ai.estimated_probability if ai else None,
            ai_impact=ai.estimated_impact if ai else None,
            human_score=hv.validated_score if hv else None,
            human_level=hv.validated_level if hv else None,
            human_probability=hv.validated_probability if hv else None,
            human_impact=hv.validated_impact if hv else None,
            validation_status=a.validation_status or "PENDIENTE",
            validator_name=hv.validator.full_name if (hv and hv.validator) else None,
            decision_date=hv.validated_at if hv else None,
            cycle=a.assessment_cycle,
            model_name=ai.model_name if ai else None,
            modification_reason=hv.modification_reason if hv else None,
            rejection_reason=hv.rejection_reason if hv else None,
            suggested_treatment=hv.suggested_treatment if hv else (ai.suggested_treatment if ai else None)
        ))
    return results


@router.get("/validations/history", response_model=List[ValidationListItemResponse])
def get_validations_history(
    search: Optional[str] = None,
    validation_status: Optional[str] = None,
    risk_level: Optional[str] = None,
    model_name: Optional[str] = None,
    validator_id: Optional[str] = None,
    date_from: Optional[str] = None,
    date_to: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Module 6 Tab 2: Full permanent audit history of ALL assessments.
    NO EVALUATION EVER DISAPPEARS AFTER BEING APPROVED, MODIFIED OR REJECTED.
    """
    query = (
        db.query(RiskAssessment)
        .join(Risk, RiskAssessment.risk_id == Risk.id)
        .filter(Risk.is_deleted == None)
    )

    if validation_status:
        query = query.filter(RiskAssessment.validation_status == validation_status)
    if search:
        search_filter = or_(
            Risk.code.ilike(f"%{search}%"),
            Risk.name.ilike(f"%{search}%")
        )
        query = query.filter(search_filter)

    assessments = query.order_by(desc(RiskAssessment.created_at)).all()

    results = []
    for a in assessments:
        ai = a.ai_assessment
        hv = a.human_validation

        # Filters
        if validator_id and (not hv or hv.validated_by_id != validator_id):
            continue
        if risk_level and (hv and hv.validated_level != risk_level) and (ai and ai.risk_level != risk_level):
            continue
        if model_name and (not ai or model_name.lower() not in ai.model_name.lower()):
            continue
        if date_from:
            try:
                df = datetime.fromisoformat(date_from)
                if a.created_at < df:
                    continue
            except Exception:
                pass
        if date_to:
            try:
                dt = datetime.fromisoformat(date_to)
                if a.created_at > dt:
                    continue
            except Exception:
                pass

        results.append(ValidationListItemResponse(
            assessment_id=a.id,
            risk_id=a.risk.id,
            risk_code=a.risk.code,
            risk_name=a.risk.name,
            ai_evaluation_date=ai.created_at if ai else a.created_at,
            ai_score=ai.calculated_score if ai else None,
            ai_level=ai.risk_level if ai else None,
            ai_probability=ai.estimated_probability if ai else None,
            ai_impact=ai.estimated_impact if ai else None,
            human_score=hv.validated_score if hv else None,
            human_level=hv.validated_level if hv else None,
            human_probability=hv.validated_probability if hv else None,
            human_impact=hv.validated_impact if hv else None,
            validation_status=a.validation_status or "PENDIENTE",
            validator_name=hv.validator.full_name if (hv and hv.validator) else None,
            decision_date=hv.validated_at if hv else None,
            cycle=a.assessment_cycle,
            model_name=ai.model_name if ai else None,
            modification_reason=hv.modification_reason if hv else None,
            rejection_reason=hv.rejection_reason if hv else None,
            suggested_treatment=hv.suggested_treatment if hv else (ai.suggested_treatment if ai else None)
        ))

    return results


@router.get("/validations/metrics", response_model=ScientificValidationMetricsResponse)
def get_validation_scientific_metrics(db: Session = Depends(get_db)):
    """
    Module 6 Scientific Governance: Compute operational metrics and XAI agreement statistics.
    """
    all_assessments = db.query(RiskAssessment).all()
    validations = db.query(HumanValidation).all()

    total = len(all_assessments)
    pending = db.query(RiskAssessment).filter(RiskAssessment.validation_status.in_(["PENDIENTE", "Pendiente Validación Humana"])).count()
    in_review = db.query(RiskAssessment).filter(RiskAssessment.validation_status == "EN_REVISION").count()
    approved = db.query(HumanValidation).filter(HumanValidation.decision == "APROBADA").count()
    modified = db.query(HumanValidation).filter(HumanValidation.decision == "MODIFICADA_Y_APROBADA").count()
    rejected = db.query(HumanValidation).filter(HumanValidation.decision == "RECHAZADA").count()
    reeval = db.query(HumanValidation).filter(HumanValidation.decision == "REEVALUACION_SOLICITADA").count()

    decided_total = len(validations)
    acceptance_rate = (approved / decided_total * 100.0) if decided_total > 0 else 0.0
    mod_rate = (modified / decided_total * 100.0) if decided_total > 0 else 0.0
    rej_rate = (rejected / decided_total * 100.0) if decided_total > 0 else 0.0
    reeval_rate = (reeval / decided_total * 100.0) if decided_total > 0 else 0.0

    # Calculate MAE of probability & impact
    prob_diffs = []
    impact_diffs = []
    score_diffs = []
    durations = []

    for v in validations:
        ai = v.assessment.ai_assessment if v.assessment else None
        if ai:
            prob_diffs.append(abs(v.validated_probability - ai.estimated_probability))
            impact_diffs.append(abs(v.validated_impact - ai.estimated_impact))
            score_diffs.append(abs(v.validated_score - ai.calculated_score))
        if v.validation_duration_seconds:
            durations.append(v.validation_duration_seconds)

    mae_p = (sum(prob_diffs) / len(prob_diffs)) if prob_diffs else 0.0
    mae_i = (sum(impact_diffs) / len(impact_diffs)) if impact_diffs else 0.0
    mean_diff = (sum(score_diffs) / len(score_diffs)) if score_diffs else 0.0
    avg_dur = (sum(durations) / len(durations)) if durations else 0.0

    return ScientificValidationMetricsResponse(
        total_evaluations=total,
        total_pending=pending,
        total_in_review=in_review,
        total_approved=approved,
        total_modified=modified,
        total_rejected=rejected,
        total_reevaluation=reeval,
        acceptance_rate_percent=round(acceptance_rate, 2),
        modification_rate_percent=round(mod_rate, 2),
        rejection_rate_percent=round(rej_rate, 2),
        reevaluation_rate_percent=round(reeval_rate, 2),
        mae_probability=round(mae_p, 3),
        mae_impact=round(mae_i, 3),
        mean_score_divergence=round(mean_diff, 2),
        avg_validation_duration_seconds=round(avg_dur, 1)
    )


# ============================================================================
# 5. RISK HISTORY & RUBRIC
# ============================================================================

@router.get("/risk/{risk_id}", response_model=List[RiskAssessmentDetailResponse])
def get_risk_assessments_history(
    risk_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Retrieve full evaluation and validation history for a risk."""
    assessments = (
        db.query(RiskAssessment)
        .filter(RiskAssessment.risk_id == risk_id)
        .order_by(desc(RiskAssessment.assessment_cycle))
        .all()
    )
    results = []
    for a in assessments:
        detail = RiskAssessmentDetailResponse.model_validate(a)
        if a.human_validation and a.human_validation.validator:
            detail.human_validation.validator_name = a.human_validation.validator.full_name
        results.append(detail)
    return results


@router.get("/rubric", response_model=RubricResponse)
def get_active_rubric(db: Session = Depends(get_db)):
    """Retrieve the current active evaluation rubric."""
    rubric = db.query(RiskRubric).filter(RiskRubric.is_active == True).first()
    if not rubric:
        raise HTTPException(status_code=404, detail="Rúbrica activa no encontrada.")
    return RubricResponse.model_validate(rubric)
