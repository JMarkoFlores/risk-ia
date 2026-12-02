"""Risk management database models."""
import uuid
from datetime import datetime, timezone
from sqlalchemy import Column, String, Text, DateTime, ForeignKey, JSON
from sqlalchemy.orm import relationship
from app.database import Base


class Risk(Base):
    __tablename__ = "risks"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    code = Column(String(50), unique=True, nullable=False, index=True)
    name = Column(String(200), nullable=False, index=True)
    description = Column(Text, nullable=False)
    
    asset_id = Column(String(36), ForeignKey("assets.id", ondelete="RESTRICT"), nullable=False, index=True)
    threat_id = Column(String(36), ForeignKey("threats.id", ondelete="RESTRICT"), nullable=False, index=True)
    vulnerability_id = Column(String(36), ForeignKey("vulnerabilities.id", ondelete="RESTRICT"), nullable=False, index=True)
    
    scenario = Column(Text, nullable=False)
    consequences = Column(Text, nullable=False)
    existing_controls = Column(Text, nullable=True)
    department = Column(String(100), nullable=False, index=True)
    owner_id = Column(String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    
    identification_date = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    status = Column(String(50), default="Pendiente de Evaluación", index=True)
    # Estados: Borrador, Pendiente de Evaluación, Evaluado por IA, Validado por Humano, En Tratamiento, Cerrado, Rechazado
    
    is_deleted = Column(DateTime, nullable=True)  # Soft delete
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))

    # Relationships
    asset = relationship("Asset", back_populates="risks")
    threat = relationship("Threat", back_populates="risks")
    vulnerability = relationship("Vulnerability", back_populates="risks")
    owner = relationship("User", back_populates="assigned_risks", foreign_keys=[owner_id])
    
    evidences = relationship("RiskEvidence", back_populates="risk", cascade="all, delete-orphan")
    assessments = relationship("RiskAssessment", back_populates="risk", cascade="all, delete-orphan")
    treatments = relationship("RiskTreatment", back_populates="risk", cascade="all, delete-orphan")


class RiskEvidence(Base):
    __tablename__ = "risk_evidences"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    risk_id = Column(String(36), ForeignKey("risks.id", ondelete="CASCADE"), nullable=False, index=True)
    filename = Column(String(255), nullable=False)
    filepath = Column(String(500), nullable=False)
    file_type = Column(String(100), nullable=True)
    file_size_bytes = Column(String(50), nullable=True)
    description = Column(Text, nullable=True)
    uploaded_by_id = Column(String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    uploaded_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    risk = relationship("Risk", back_populates="evidences")
