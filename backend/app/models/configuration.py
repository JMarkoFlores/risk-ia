"""System configuration and versioning models."""
import uuid
from datetime import datetime, timezone
from sqlalchemy import Column, String, Text, Integer, Boolean, DateTime, JSON
from app.database import Base


class CriticalityThreshold(Base):
    __tablename__ = "criticality_thresholds"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    level_name = Column(String(50), nullable=False)  # Bajo, Medio, Alto, Crítico
    min_score = Column(Integer, nullable=False)
    max_score = Column(Integer, nullable=False)
    color_hex = Column(String(10), nullable=False)
    description = Column(Text, nullable=True)
    is_active = Column(Boolean, default=True)


class PromptVersion(Base):
    __tablename__ = "prompt_versions"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    version = Column(String(50), unique=True, nullable=False, index=True)
    name = Column(String(150), nullable=False)
    system_prompt = Column(Text, nullable=False)
    user_prompt_template = Column(Text, nullable=False)
    description = Column(Text, nullable=True)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))


class AIModelConfig(Base):
    __tablename__ = "ai_model_configs"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    provider = Column(String(50), nullable=False)  # mock, openai, groq, ollama, langflow
    model_name = Column(String(100), nullable=False)
    temperature = Column(Integer, default=0)  # scaled or float stored
    max_tokens = Column(Integer, default=1500)
    is_default = Column(Boolean, default=False)
    parameters_json = Column(JSON, nullable=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))


class ReportHistory(Base):
    __tablename__ = "report_history"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    report_type = Column(String(100), nullable=False)  # Operational, Executive, Scientific, Audit
    format = Column(String(20), nullable=False)        # PDF, DOCX, XLSX
    filename = Column(String(255), nullable=False)
    filepath = Column(String(500), nullable=False)
    generated_by = Column(String(100), nullable=False)
    filters_applied = Column(JSON, nullable=True)
    record_count = Column(Integer, default=0)
    generated_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), index=True)
