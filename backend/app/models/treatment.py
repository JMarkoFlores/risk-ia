"""Risk Treatment and Monitoring database models."""
import uuid
from datetime import datetime, timezone
from sqlalchemy import Column, String, Text, Integer, Float, DateTime, ForeignKey, JSON
from sqlalchemy.orm import relationship
from app.database import Base


class RiskTreatment(Base):
    __tablename__ = "risk_treatments"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    risk_id = Column(String(36), ForeignKey("risks.id", ondelete="CASCADE"), nullable=False, index=True)
    
    # Strategy: Evitar, Mitigar, Transferir, Aceptar
    strategy = Column(String(50), nullable=False, index=True)
    title = Column(String(200), nullable=False)
    description = Column(Text, nullable=False)
    associated_controls = Column(JSON, nullable=True)  # List of controls
    
    owner_id = Column(String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    start_date = Column(DateTime, nullable=False)
    due_date = Column(DateTime, nullable=False, index=True)
    estimated_budget = Column(Float, default=0.0)
    progress_percent = Column(Integer, default=0)  # 0 to 100
    
    status = Column(String(50), default="Planificado", index=True)
    # Status: Planificado, En Progreso, Completado, Vencido, Cancelado
    
    # Residual Risk Evaluation
    residual_probability = Column(Integer, nullable=True)  # 1..5
    residual_impact = Column(Integer, nullable=True)       # 1..5
    residual_score = Column(Integer, nullable=True)        # P * I
    residual_level = Column(String(50), nullable=True)     # Bajo, Medio, Alto, Crítico
    residual_justification = Column(Text, nullable=True)
    
    closed_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))

    risk = relationship("Risk", back_populates="treatments")
    owner = relationship("User", foreign_keys=[owner_id])
    actions = relationship("TreatmentAction", back_populates="treatment", cascade="all, delete-orphan")
    progress_logs = relationship("TreatmentProgress", back_populates="treatment", cascade="all, delete-orphan")


class TreatmentAction(Base):
    __tablename__ = "treatment_actions"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    treatment_id = Column(String(36), ForeignKey("risk_treatments.id", ondelete="CASCADE"), nullable=False, index=True)
    title = Column(String(200), nullable=False)
    description = Column(Text, nullable=True)
    assigned_to = Column(String(150), nullable=True)
    due_date = Column(DateTime, nullable=True)
    is_completed = Column(Integer, default=0)  # 0 or 1
    completed_at = Column(DateTime, nullable=True)

    treatment = relationship("RiskTreatment", back_populates="actions")


class TreatmentProgress(Base):
    __tablename__ = "treatment_progress"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    treatment_id = Column(String(36), ForeignKey("risk_treatments.id", ondelete="CASCADE"), nullable=False, index=True)
    recorded_by_id = Column(String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    progress_percent = Column(Integer, nullable=False)
    notes = Column(Text, nullable=False)
    evidence_url = Column(String(500), nullable=True)
    recorded_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    treatment = relationship("RiskTreatment", back_populates="progress_logs")


class RiskReview(Base):
    __tablename__ = "risk_reviews"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    risk_id = Column(String(36), ForeignKey("risks.id", ondelete="CASCADE"), nullable=False, index=True)
    reviewer_id = Column(String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    review_date = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    next_review_date = Column(DateTime, nullable=False)
    observations = Column(Text, nullable=False)
    status = Column(String(50), default="Conforme")
