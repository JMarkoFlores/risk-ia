"""Risk management business logic and deterministic calculation engine."""
from typing import Tuple, List, Optional, Dict, Any
from sqlalchemy.orm import Session
from sqlalchemy import or_, desc
from app.models.risk import Risk, RiskEvidence
from app.models.assessment import RiskAssessment, AIAssessment, HumanValidation
from app.models.configuration import CriticalityThreshold


def calculate_risk_score_and_level(db: Session, probability: int, impact: int) -> Tuple[int, str]:
    """
    Deterministic risk score calculation:
    Score = Probability * Impact (1..25).
    Thresholds configured dynamically in database with default fallback:
      - Bajo: 1 - 4
      - Medio: 5 - 9
      - Alto: 10 - 16
      - Crítico: 17 - 25
    """
    # Enforce strictly 1..5 bounds
    p = max(1, min(5, int(probability)))
    i = max(1, min(5, int(impact)))
    score = p * i

    # Query active thresholds
    thresholds = db.query(CriticalityThreshold).filter(CriticalityThreshold.is_active == True).all()
    if thresholds:
        for t in thresholds:
            if t.min_score <= score <= t.max_score:
                return score, t.level_name

    # Default ISO/IEC 27005 rubric thresholds fallback
    if score <= 4:
        return score, "Bajo"
    elif score <= 9:
        return score, "Medio"
    elif score <= 16:
        return score, "Alto"
    else:
        return score, "Crítico"


def get_latest_risk_assessment_summary(db: Session, risk_id: str) -> Dict[str, Any]:
    """Retrieve the latest assessment scores and validation status for a risk."""
    assessment = (
        db.query(RiskAssessment)
        .filter(RiskAssessment.risk_id == risk_id)
        .order_by(desc(RiskAssessment.assessment_cycle))
        .first()
    )
    if not assessment:
        return {
            "current_score": None,
            "current_level": None,
            "has_ai_assessment": False,
            "is_human_validated": False,
            "status": "Pendiente de Evaluación"
        }

    if assessment.human_validation:
        return {
            "current_score": assessment.human_validation.validated_score,
            "current_level": assessment.human_validation.validated_level,
            "has_ai_assessment": bool(assessment.ai_assessment),
            "is_human_validated": True,
            "status": assessment.status
        }
    elif assessment.ai_assessment:
        return {
            "current_score": assessment.ai_assessment.calculated_score,
            "current_level": assessment.ai_assessment.risk_level,
            "has_ai_assessment": True,
            "is_human_validated": False,
            "status": "Pendiente Validación Humana"
        }

    return {
        "current_score": None,
        "current_level": None,
        "has_ai_assessment": False,
        "is_human_validated": False,
        "status": assessment.status
    }
