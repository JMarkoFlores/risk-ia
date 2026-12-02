"""Risk Management API router (Module 4)."""
import os
import shutil
import uuid
from datetime import datetime, timezone
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status, Request, UploadFile, File, Form
from sqlalchemy.orm import Session
from sqlalchemy import or_, desc

from app.database import get_db
from app.config import settings
from app.models.risk import Risk, RiskEvidence
from app.models.user import User
from app.schemas.risk import RiskCreate, RiskUpdate, RiskResponse, RiskEvidenceResponse
from app.dependencies import get_current_user, get_client_ip
from app.services.risk_service import get_latest_risk_assessment_summary
from app.services.audit_service import record_audit_log
from app.services.webhook_service import trigger_n8n_webhook

router = APIRouter(prefix="/risks", tags=["Gestión de Riesgos"])


@router.get("", response_model=List[RiskResponse])
def list_risks(
    department: Optional[str] = None,
    status: Optional[str] = None,
    search: Optional[str] = None,
    skip: int = 0,
    limit: int = 50,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """List and filter cybersecurity risks with calculated summary scores."""
    query = db.query(Risk).filter(Risk.is_deleted == None)
    
    if department:
        query = query.filter(Risk.department == department)
    if status:
        query = query.filter(Risk.status == status)
    if search:
        search_filter = or_(
            Risk.name.ilike(f"%{search}%"),
            Risk.code.ilike(f"%{search}%"),
            Risk.scenario.ilike(f"%{search}%")
        )
        query = query.filter(search_filter)

    risks = query.order_by(desc(Risk.created_at)).offset(skip).limit(limit).all()
    
    responses = []
    for r in risks:
        summary = get_latest_risk_assessment_summary(db, r.id)
        resp = RiskResponse.model_validate(r)
        resp.current_score = summary["current_score"]
        resp.current_level = summary["current_level"]
        resp.has_ai_assessment = summary["has_ai_assessment"]
        resp.is_human_validated = summary["is_human_validated"]
        responses.append(resp)
        
    return responses


@router.post("", response_model=RiskResponse, status_code=status.HTTP_201_CREATED)
async def create_risk(
    risk_in: RiskCreate,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Register a new cybersecurity risk scenario."""
    if db.query(Risk).filter(Risk.code == risk_in.code, Risk.is_deleted == None).first():
        raise HTTPException(status_code=400, detail="El identificador de riesgo ya existe.")

    risk = Risk(
        code=risk_in.code,
        name=risk_in.name,
        description=risk_in.description,
        asset_id=risk_in.asset_id,
        threat_id=risk_in.threat_id,
        vulnerability_id=risk_in.vulnerability_id,
        scenario=risk_in.scenario,
        consequences=risk_in.consequences,
        existing_controls=risk_in.existing_controls,
        department=risk_in.department,
        owner_id=risk_in.owner_id or current_user.id,
        status="Pendiente de Evaluación"
    )
    db.add(risk)
    db.commit()
    db.refresh(risk)

    record_audit_log(
        db, module="Riesgos", action="CREATE_RISK",
        username=current_user.username, user_id=current_user.id,
        entity_name="Risk", entity_id=risk.id, ip_address=get_client_ip(request),
        details={"code": risk.code, "name": risk.name, "department": risk.department}
    )

    # Dispatch n8n event for risk creation
    await trigger_n8n_webhook("risk.created", {
        "risk_id": risk.id,
        "code": risk.code,
        "name": risk.name,
        "department": risk.department,
        "asset_id": risk.asset_id,
        "threat_id": risk.threat_id,
        "vulnerability_id": risk.vulnerability_id
    }, db=db)

    resp = RiskResponse.model_validate(risk)
    return resp


@router.get("/{risk_id}", response_model=RiskResponse)
def get_risk(
    risk_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Retrieve full risk details."""
    risk = db.query(Risk).filter(Risk.id == risk_id, Risk.is_deleted == None).first()
    if not risk:
        raise HTTPException(status_code=404, detail="Riesgo no encontrado.")
    
    summary = get_latest_risk_assessment_summary(db, risk.id)
    resp = RiskResponse.model_validate(risk)
    resp.current_score = summary["current_score"]
    resp.current_level = summary["current_level"]
    resp.has_ai_assessment = summary["has_ai_assessment"]
    resp.is_human_validated = summary["is_human_validated"]
    return resp


@router.put("/{risk_id}", response_model=RiskResponse)
def update_risk(
    risk_id: str,
    risk_in: RiskUpdate,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Update risk scenario and existing controls."""
    risk = db.query(Risk).filter(Risk.id == risk_id, Risk.is_deleted == None).first()
    if not risk:
        raise HTTPException(status_code=404, detail="Riesgo no encontrado.")

    for field, val in risk_in.model_dump(exclude_unset=True).items():
        setattr(risk, field, val)

    db.commit()
    db.refresh(risk)

    record_audit_log(
        db, module="Riesgos", action="UPDATE_RISK",
        username=current_user.username, user_id=current_user.id,
        entity_name="Risk", entity_id=risk.id, ip_address=get_client_ip(request)
    )
    return RiskResponse.model_validate(risk)


@router.post("/{risk_id}/evidences", response_model=RiskEvidenceResponse)
async def upload_risk_evidence(
    risk_id: str,
    file: UploadFile = File(...),
    description: Optional[str] = Form(None),
    request: Request = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Upload documentary or technical evidence for a risk."""
    risk = db.query(Risk).filter(Risk.id == risk_id, Risk.is_deleted == None).first()
    if not risk:
        raise HTTPException(status_code=404, detail="Riesgo no encontrado.")

    os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
    file_id = str(uuid.uuid4())
    ext = os.path.splitext(file.filename)[1]
    safe_filename = f"{file_id}{ext}"
    target_path = os.path.join(settings.UPLOAD_DIR, safe_filename)

    with open(target_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    file_size = os.path.getsize(target_path)

    evidence = RiskEvidence(
        risk_id=risk.id,
        filename=file.filename,
        filepath=target_path,
        file_type=file.content_type,
        file_size_bytes=str(file_size),
        description=description,
        uploaded_by_id=current_user.id
    )
    db.add(evidence)
    db.commit()
    db.refresh(evidence)

    record_audit_log(
        db, module="Riesgos", action="UPLOAD_EVIDENCE",
        username=current_user.username, user_id=current_user.id,
        entity_name="RiskEvidence", entity_id=evidence.id, ip_address=get_client_ip(request),
        details={"filename": file.filename, "size": file_size}
    )

    return RiskEvidenceResponse.model_validate(evidence)


@router.delete("/{risk_id}")
def delete_risk(
    risk_id: str,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Soft delete a risk scenario with audit logging."""
    risk = db.query(Risk).filter(Risk.id == risk_id, Risk.is_deleted == None).first()
    if not risk:
        raise HTTPException(status_code=404, detail="Riesgo no encontrado.")

    risk.is_deleted = datetime.now(timezone.utc)
    risk.status = "Cerrado"
    db.commit()

    record_audit_log(
        db, module="Riesgos", action="SOFT_DELETE_RISK",
        username=current_user.username, user_id=current_user.id,
        entity_name="Risk", entity_id=risk.id, ip_address=get_client_ip(request)
    )
    return {"message": "Riesgo archivado correctamente."}
