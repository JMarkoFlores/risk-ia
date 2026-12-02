"""Risk Treatment and Monitoring API router (Modules 7 & 8)."""
from typing import List, Optional
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, status, Request
from sqlalchemy.orm import Session
from sqlalchemy import desc

from app.database import get_db
from app.models.risk import Risk
from app.models.treatment import RiskTreatment, TreatmentAction, TreatmentProgress
from app.models.user import User
from app.schemas.treatment import (
    TreatmentCreate, TreatmentResponse, TreatmentActionCreate,
    TreatmentActionResponse, TreatmentProgressCreate, TreatmentProgressResponse,
    ResidualRiskUpdate
)
from app.dependencies import get_current_user, require_role, get_client_ip
from app.services.treatment_service import update_residual_risk
from app.services.audit_service import record_audit_log
from app.services.webhook_service import trigger_n8n_webhook

router = APIRouter(prefix="/treatments", tags=["Tratamiento y Monitoreo"])


@router.get("", response_model=List[TreatmentResponse])
def list_treatments(
    strategy: Optional[str] = None,
    status: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """List risk treatment plans."""
    query = db.query(RiskTreatment)
    if strategy:
        query = query.filter(RiskTreatment.strategy == strategy)
    if status:
        query = query.filter(RiskTreatment.status == status)

    treatments = query.order_by(desc(RiskTreatment.created_at)).all()
    results = []
    for t in treatments:
        resp = TreatmentResponse.model_validate(t)
        resp.risk_code = t.risk.code
        resp.risk_name = t.risk.name
        if t.owner:
            resp.owner_name = t.owner.full_name
        results.append(resp)
    return results


@router.post("", response_model=TreatmentResponse, status_code=status.HTTP_201_CREATED)
async def create_treatment(
    treat_in: TreatmentCreate,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Register a new risk treatment plan."""
    risk = db.query(Risk).filter(Risk.id == treat_in.risk_id, Risk.is_deleted == None).first()
    if not risk:
        raise HTTPException(status_code=404, detail="Riesgo no encontrado.")

    treatment = RiskTreatment(
        risk_id=treat_in.risk_id,
        strategy=treat_in.strategy,
        title=treat_in.title,
        description=treat_in.description,
        associated_controls=treat_in.associated_controls or [],
        owner_id=treat_in.owner_id or current_user.id,
        start_date=treat_in.start_date,
        due_date=treat_in.due_date,
        estimated_budget=treat_in.estimated_budget or 0.0,
        progress_percent=0,
        status="Planificado"
    )
    db.add(treatment)
    db.commit()
    db.refresh(treatment)

    # Add initial actions if provided
    if treat_in.actions:
        for a in treat_in.actions:
            act = TreatmentAction(
                treatment_id=treatment.id,
                title=a.title,
                description=a.description,
                assigned_to=a.assigned_to,
                due_date=a.due_date
            )
            db.add(act)
        db.commit()

    risk.status = "En Tratamiento"
    db.commit()

    record_audit_log(
        db, module="Tratamientos", action="CREATE_TREATMENT",
        username=current_user.username, user_id=current_user.id,
        entity_name="RiskTreatment", entity_id=treatment.id, ip_address=get_client_ip(request),
        details={"risk_code": risk.code, "strategy": treatment.strategy}
    )

    # Trigger n8n notification for owner assignment
    await trigger_n8n_webhook("ASSIGN_OWNER", {
        "treatment_id": treatment.id,
        "risk_code": risk.code,
        "title": treatment.title,
        "owner_id": treatment.owner_id,
        "due_date": treatment.due_date.isoformat()
    })

    resp = TreatmentResponse.model_validate(treatment)
    resp.risk_code = risk.code
    resp.risk_name = risk.name
    return resp


@router.get("/{treatment_id}", response_model=TreatmentResponse)
def get_treatment(
    treatment_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Retrieve full treatment details, actions, and progress logs."""
    treatment = db.query(RiskTreatment).filter(RiskTreatment.id == treatment_id).first()
    if not treatment:
        raise HTTPException(status_code=404, detail="Tratamiento no encontrado.")
    
    resp = TreatmentResponse.model_validate(treatment)
    resp.risk_code = treatment.risk.code
    resp.risk_name = treatment.risk.name
    if treatment.owner:
        resp.owner_name = treatment.owner.full_name
    return resp


@router.post("/{treatment_id}/progress", response_model=TreatmentProgressResponse)
def add_progress(
    treatment_id: str,
    prog_in: TreatmentProgressCreate,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Log an execution progress milestone on a treatment plan."""
    treatment = db.query(RiskTreatment).filter(RiskTreatment.id == treatment_id).first()
    if not treatment:
        raise HTTPException(status_code=404, detail="Tratamiento no encontrado.")

    progress = TreatmentProgress(
        treatment_id=treatment.id,
        recorded_by_id=current_user.id,
        progress_percent=prog_in.progress_percent,
        notes=prog_in.notes,
        evidence_url=prog_in.evidence_url
    )
    db.add(progress)

    # Update treatment progress
    treatment.progress_percent = prog_in.progress_percent
    if prog_in.progress_percent == 100:
        treatment.status = "Completado"
        treatment.closed_at = datetime.now(timezone.utc)
    elif prog_in.progress_percent > 0:
        treatment.status = "En Progreso"

    db.commit()
    db.refresh(progress)

    record_audit_log(
        db, module="Tratamientos", action="LOG_PROGRESS",
        username=current_user.username, user_id=current_user.id,
        entity_name="TreatmentProgress", entity_id=progress.id, ip_address=get_client_ip(request),
        details={"progress_percent": prog_in.progress_percent}
    )
    return TreatmentProgressResponse.model_validate(progress)


@router.post("/{treatment_id}/residual-risk", response_model=TreatmentResponse)
def evaluate_residual_risk(
    treatment_id: str,
    res_in: ResidualRiskUpdate,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Evaluate residual risk post-treatment controls.
    Enforces deterministic P * I calculation and threshold assignment.
    """
    try:
        treatment = update_residual_risk(
            db,
            treatment_id=treatment_id,
            residual_probability=res_in.residual_probability,
            residual_impact=res_in.residual_impact,
            justification=res_in.residual_justification
        )
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))

    record_audit_log(
        db, module="Tratamientos", action="EVALUATE_RESIDUAL_RISK",
        username=current_user.username, user_id=current_user.id,
        entity_name="RiskTreatment", entity_id=treatment.id, ip_address=get_client_ip(request),
        details={
            "residual_prob": res_in.residual_probability,
            "residual_impact": res_in.residual_impact,
            "residual_score": treatment.residual_score,
            "residual_level": treatment.residual_level
        }
    )

    resp = TreatmentResponse.model_validate(treatment)
    resp.risk_code = treatment.risk.code
    resp.risk_name = treatment.risk.name
    return resp
