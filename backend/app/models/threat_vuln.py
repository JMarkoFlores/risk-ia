"""Threats, Vulnerabilities and Controls catalogs."""
import uuid
from datetime import datetime, timezone
from sqlalchemy import Column, String, Text, DateTime, ForeignKey, Boolean
from sqlalchemy.orm import relationship
from app.database import Base


class ThreatCategory(Base):
    __tablename__ = "threat_categories"
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    code = Column(String(50), unique=True, nullable=False)
    name = Column(String(150), nullable=False)
    description = Column(Text, nullable=True)

    threats = relationship("Threat", back_populates="category")


class Threat(Base):
    __tablename__ = "threats"
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    code = Column(String(50), unique=True, nullable=False, index=True)
    name = Column(String(200), nullable=False)
    description = Column(Text, nullable=True)
    category_id = Column(String(36), ForeignKey("threat_categories.id"), nullable=True)
    source_type = Column(String(100), default="Humana / Externa")  # Natural, Humana interna, Humana externa, Tecnológica
    identification_source = Column(String(150), default="Interna / Identificación Operativa")
    is_active = Column(Boolean, default=True, index=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))

    category = relationship("ThreatCategory", back_populates="threats")
    risks = relationship("Risk", back_populates="threat")


class VulnerabilityCategory(Base):
    __tablename__ = "vulnerability_categories"
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    code = Column(String(50), unique=True, nullable=False)
    name = Column(String(150), nullable=False)
    description = Column(Text, nullable=True)

    vulnerabilities = relationship("Vulnerability", back_populates="category")


class Vulnerability(Base):
    __tablename__ = "vulnerabilities"
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    code = Column(String(50), unique=True, nullable=False, index=True)
    name = Column(String(200), nullable=False)
    description = Column(Text, nullable=True)
    category_id = Column(String(36), ForeignKey("vulnerability_categories.id"), nullable=True)
    severity_level = Column(String(50), default="Media")  # Baja, Media, Alta, Crítica
    asset_id = Column(String(36), ForeignKey("assets.id", ondelete="SET NULL"), nullable=True)
    cve_cwe_reference = Column(String(100), nullable=True)
    identification_source = Column(String(150), default="Escaneo de Vulnerabilidades / CISA")
    is_active = Column(Boolean, default=True, index=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))

    category = relationship("VulnerabilityCategory", back_populates="vulnerabilities")
    asset = relationship("Asset")
    risks = relationship("Risk", back_populates="vulnerability")


class ExistingControl(Base):
    __tablename__ = "existing_controls"
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    code = Column(String(50), unique=True, nullable=False)
    name = Column(String(200), nullable=False)
    control_type = Column(String(50), default="Preventivo")  # Preventivo, Detectivo, Correctivo
    iso_standard = Column(String(100), default="ISO/IEC 27001:2022 Anexo A")
    normative_reference = Column(String(150), nullable=True)
    objective = Column(Text, nullable=True)
    responsible = Column(String(150), nullable=True)
    is_custom = Column(Boolean, default=False, index=True)
    is_active = Column(Boolean, default=True, index=True)
    description = Column(Text, nullable=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))


class IdentificationSource(Base):
    __tablename__ = "identification_sources"
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    name = Column(String(150), unique=True, nullable=False)
    description = Column(Text, nullable=True)
