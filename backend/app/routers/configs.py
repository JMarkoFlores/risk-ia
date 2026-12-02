"""System Configuration and Catalogs API router (Module 16)."""
from typing import List
from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.configuration import CriticalityThreshold, PromptVersion, AIModelConfig
from app.models.assessment import RiskRubric
from app.models.user import User
from app.schemas.config import (
    CriticalityThresholdResponse, CriticalityThresholdUpdate,
    PromptVersionResponse, AIModelConfigResponse
)
from app.schemas.assessment import RubricResponse
from app.dependencies import require_role, get_client_ip
from app.services.audit_service import record_audit_log

router = APIRouter(prefix="/configs", tags=["Configuración y Catálogos"])


@router.get("/thresholds", response_model=List[CriticalityThresholdResponse])
def get_thresholds(db: Session = Depends(get_db)):
    """Retrieve criticality thresholds (Bajo, Medio, Alto, Crítico)."""
    thresholds = db.query(CriticalityThreshold).all()
    return [CriticalityThresholdResponse.model_validate(t) for t in thresholds]


@router.put("/thresholds/{threshold_id}", response_model=CriticalityThresholdResponse)
def update_threshold(
    threshold_id: str,
    th_in: CriticalityThresholdUpdate,
    request: Request,
    db: Session = Depends(get_db),
    admin: User = Depends(require_role(["Administrador"]))
):
    """Update criticality score ranges and color indicators."""
    th = db.query(CriticalityThreshold).filter(CriticalityThreshold.id == threshold_id).first()
    if not th:
        raise HTTPException(status_code=404, detail="Umbral no encontrado.")

    th.min_score = th_in.min_score
    th.max_score = th_in.max_score
    th.color_hex = th_in.color_hex
    if th_in.description:
        th.description = th_in.description

    db.commit()
    db.refresh(th)

    record_audit_log(
        db, module="Configuración", action="UPDATE_THRESHOLD",
        username=admin.username, user_id=admin.id, ip_address=get_client_ip(request),
        details={"level": th.level_name, "range": f"{th.min_score}-{th.max_score}"}
    )
    return CriticalityThresholdResponse.model_validate(th)


@router.get("/prompts", response_model=List[PromptVersionResponse])
def get_prompts(db: Session = Depends(get_db)):
    """List system prompt templates and versions."""
    prompts = db.query(PromptVersion).all()
    return [PromptVersionResponse.model_validate(p) for p in prompts]


@router.get("/ai-models", response_model=List[AIModelConfigResponse])
def get_ai_models(db: Session = Depends(get_db)):
    """List configured AI providers and models."""
    models = db.query(AIModelConfig).all()
    return [AIModelConfigResponse.model_validate(m) for m in models]
