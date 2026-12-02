"""Scientific research and experimental evaluation models."""
import uuid
from datetime import datetime, timezone
from sqlalchemy import Column, String, Text, Integer, Float, Boolean, DateTime, ForeignKey, JSON
from sqlalchemy.orm import relationship
from app.database import Base


class Experiment(Base):
    __tablename__ = "experiments"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    code = Column(String(50), unique=True, nullable=False, index=True)
    title = Column(String(200), nullable=False)
    objective = Column(Text, nullable=False)
    system_version = Column(String(50), default="1.0.0")
    
    model_used = Column(String(100), nullable=False)
    inference_config = Column(JSON, nullable=True)  # temperature, max_tokens, provider
    prompt_version = Column(String(50), nullable=False)
    rubric_version = Column(String(50), nullable=False)
    dataset_name = Column(String(150), nullable=False)
    sample_count = Column(Integer, nullable=False)
    
    # Summary Scientific Metrics
    concordance_rate = Column(Float, nullable=True)        # % identical scores
    weighted_kappa = Column(Float, nullable=True)          # Cohen's quadratic weighted kappa
    mae_probability = Column(Float, nullable=True)         # Mean Absolute Error for Prob
    mae_impact = Column(Float, nullable=True)              # Mean Absolute Error for Impact
    mae_score = Column(Float, nullable=True)               # Mean Absolute Error for Risk Score
    acceptance_rate = Column(Float, nullable=True)         # % accepted without change
    modification_rate = Column(Float, nullable=True)       # % modified by human
    avg_evaluation_latency_ms = Column(Float, nullable=True)
    avg_human_validation_sec = Column(Float, nullable=True)
    
    is_synthetic_dataset = Column(Boolean, default=True)   # Explicitly flagged
    results_summary_json = Column(JSON, nullable=True)
    
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    results = relationship("ExperimentResult", back_populates="experiment", cascade="all, delete-orphan")


class ExperimentResult(Base):
    __tablename__ = "experiment_results"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    experiment_id = Column(String(36), ForeignKey("experiments.id", ondelete="CASCADE"), nullable=False, index=True)
    case_identifier = Column(String(100), nullable=False)
    scenario_description = Column(Text, nullable=True)
    
    ai_probability = Column(Integer, nullable=False)
    ai_impact = Column(Integer, nullable=False)
    ai_score = Column(Integer, nullable=False)
    ai_level = Column(String(50), nullable=False)
    
    human_probability = Column(Integer, nullable=False)
    human_impact = Column(Integer, nullable=False)
    human_score = Column(Integer, nullable=False)
    human_level = Column(String(50), nullable=False)
    
    is_exact_agreement = Column(Boolean, nullable=False)
    abs_diff_probability = Column(Integer, nullable=False)
    abs_diff_impact = Column(Integer, nullable=False)
    abs_diff_score = Column(Integer, nullable=False)
    
    was_accepted_by_human = Column(Boolean, default=True)
    human_modification_reason = Column(Text, nullable=True)
    latency_ms = Column(Integer, default=0)
    
    experiment = relationship("Experiment", back_populates="results")
