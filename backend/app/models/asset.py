"""Asset management database models."""
import uuid
from datetime import datetime, timezone
from sqlalchemy import Column, String, Text, Integer, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from app.database import Base


class Asset(Base):
    __tablename__ = "assets"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    code = Column(String(50), unique=True, nullable=False, index=True)
    name = Column(String(150), nullable=False, index=True)
    description = Column(Text, nullable=True)
    category = Column(String(100), nullable=False, index=True)  # Hardware, Software, Información, Personas, Instalaciones, Servicios
    owner = Column(String(150), nullable=False)
    department = Column(String(100), nullable=False, index=True)
    location = Column(String(150), nullable=False)  # Nube AWS, On-Premise Datacenter, etc.
    classification = Column(String(50), nullable=False, default="Confidencial")  # Pública, Interna, Confidencial, Crítica/Restringida
    
    # CIA Triad valuation (1 - 5 scale)
    confidentiality = Column(Integer, nullable=False, default=3)
    integrity = Column(Integer, nullable=False, default=3)
    availability = Column(Integer, nullable=False, default=3)
    
    status = Column(String(50), nullable=False, default="Activo")  # Activo, En Mantenimiento, Retirado
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))

    risks = relationship("Risk", back_populates="asset")
