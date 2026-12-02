"""Assessment and Validation models."""
import uuid
from datetime import datetime, timezone
from sqlalchemy import Column, String, Text, Integer, Float, Boolean, DateTime, ForeignKey, JSON
from sqlalchemy.orm import relationship
from app.database import Base


class RiskRubric(Base):
    __tablename__ = "risk_rubrics"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    version = Column(String(50), nullable=False, unique=True, index=True)
    name = Column(String(150), nullable=False)
    description = Column(Text, nullable=True)
    is_active = Column(Boolean, default=True)
    
    # JSON structure defining observable criteria for probability levels 1..5 and impact levels 1..5
    # e.g., {"probability": {"1": "Muy Improbable...", "5": "Casi Seguro..."}, "impact": {"1": "Insignificante...", "5": "Catastrófico..."}}
    criteria_json = Column(JSON, nullable=False)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))


class RiskAssessment(Base):
    __tablename__ = "risk_assessments"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    risk_id = Column(String(36), ForeignKey("risks.id", ondelete="CASCADE"), nullable=False, index=True)
    assessment_cycle = Column(Integer, default=1)
    status = Column(String(50), default="Pendiente Validación Humana")  # Pendiente Validación Humana, Aprobado, Modificado, Rechazado
    inference_status = Column(String(50), default="Completado", index=True)  # No evaluado, En cola, Procesando, Completado, Error
    validation_status = Column(String(50), default="PENDIENTE", index=True)  # PENDIENTE, EN_REVISION, APROBADA, MODIFICADA_Y_APROBADA, RECHAZADA, REEVALUACION_SOLICITADA
    execution_id = Column(String(36), default=lambda: str(uuid.uuid4()))
    review_started_at = Column(DateTime, nullable=True)
    reviewer_id = Column(String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    risk = relationship("Risk", back_populates="assessments")
    reviewer = relationship("User", foreign_keys=[reviewer_id])
    ai_assessment = relationship("AIAssessment", back_populates="assessment", uselist=False, cascade="all, delete-orphan")
    human_validation = relationship("HumanValidation", back_populates="assessment", uselist=False, cascade="all, delete-orphan")


class AIAssessment(Base):
    __tablename__ = "ai_assessments"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    assessment_id = Column(String(36), ForeignKey("risk_assessments.id", ondelete="CASCADE"), nullable=False, index=True)
    
    # 1 - 5 scales
    estimated_probability = Column(Integer, nullable=False)
    estimated_impact = Column(Integer, nullable=False)
    calculated_score = Column(Integer, nullable=False)  # P * I (deterministic 1..25)
    risk_level = Column(String(50), nullable=False)    # Bajo, Medio, Alto, Crítico
    
    confidence_score = Column(Float, nullable=False, default=0.85)  # 0.0 - 1.0
    uncertainty_flag = Column(Boolean, default=False)              # True if model lacks sufficient evidence
    needs_human_review = Column(Boolean, default=True)
    
    factors_json = Column(JSON, nullable=True)          # List of factors considered
    evidences_considered = Column(JSON, nullable=True)  # References to input evidence
    justification = Column(Text, nullable=False)        # Structured explanation
    suggested_treatment = Column(String(50), nullable=False)  # Evitar, Mitigar, Transferir, Aceptar
    recommended_controls = Column(JSON, nullable=True)  # Recommended ISO 27001 / NIST controls
    
    model_name = Column(String(100), nullable=False)
    provider_type = Column(String(50), default="mock")  # mock, openai, groq, ollama, langflow
    execution_id = Column(String(36), nullable=True)
    inference_status = Column(String(50), default="Completado")
    is_demo_mode = Column(Boolean, default=False)
    prompt_version = Column(String(50), nullable=False)
    rubric_version = Column(String(50), nullable=False)
    raw_response = Column(Text, nullable=True)
    evaluation_duration_ms = Column(Integer, default=0)
    
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    assessment = relationship("RiskAssessment", back_populates="ai_assessment")


class HumanValidation(Base):
    __tablename__ = "human_validations"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    assessment_id = Column(String(36), ForeignKey("risk_assessments.id", ondelete="CASCADE"), nullable=False, index=True)
    
    decision = Column(String(50), nullable=False)  # PENDIENTE, EN_REVISION, APROBADA, MODIFICADA_Y_APROBADA, RECHAZADA, REEVALUACION_SOLICITADA
    
    validated_probability = Column(Integer, nullable=False)
    validated_impact = Column(Integer, nullable=False)
    validated_score = Column(Integer, nullable=False)  # P * I (deterministic)
    validated_level = Column(String(50), nullable=False)
    
    suggested_treatment = Column(String(50), nullable=True)  # Validated treatment
    is_modified = Column(Boolean, default=False)
    modification_reason = Column(Text, nullable=True)  # Mandatory if is_modified or decision == Modificada / MODIFICADA_Y_APROBADA
    rejection_reason = Column(Text, nullable=True)     # Mandatory if decision == RECHAZADA
    
    validated_by_id = Column(String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    validation_duration_seconds = Column(Integer, default=0)
    validated_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    
    rubric_version = Column(String(50), nullable=False)
    model_version = Column(String(50), nullable=False)

    assessment = relationship("RiskAssessment", back_populates="human_validation")
    validator = relationship("User", foreign_keys=[validated_by_id])
