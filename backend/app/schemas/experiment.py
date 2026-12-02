"""Scientific Experimentation and Metrics schemas."""
from datetime import datetime
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field


class ExperimentCreate(BaseModel):
    code: str = Field(..., max_length=50)
    title: str = Field(..., max_length=200)
    objective: str
    model_used: str = "gpt-4o"
    prompt_version: str = "v1.0"
    rubric_version: str = "v1.0"
    dataset_name: str = "Synthetic-CyberRisk-100"
    sample_count: int = 50
    is_synthetic_dataset: bool = True
    inference_config: Optional[Dict[str, Any]] = {"temperature": 0.0, "max_tokens": 1500}


class ExperimentResultResponse(BaseModel):
    id: str
    case_identifier: str
    scenario_description: Optional[str] = None
    ai_probability: int
    ai_impact: int
    ai_score: int
    ai_level: str
    human_probability: int
    human_impact: int
    human_score: int
    human_level: str
    is_exact_agreement: bool
    abs_diff_probability: int
    abs_diff_impact: int
    abs_diff_score: int
    was_accepted_by_human: bool
    human_modification_reason: Optional[str] = None
    latency_ms: int

    class Config:
        from_attributes = True


class ExperimentResponse(BaseModel):
    id: str
    code: str
    title: str
    objective: str
    system_version: str
    model_used: str
    prompt_version: str
    rubric_version: str
    dataset_name: str
    sample_count: int
    concordance_rate: Optional[float] = None
    weighted_kappa: Optional[float] = None
    mae_probability: Optional[float] = None
    mae_impact: Optional[float] = None
    mae_score: Optional[float] = None
    acceptance_rate: Optional[float] = None
    modification_rate: Optional[float] = None
    avg_evaluation_latency_ms: Optional[float] = None
    avg_human_validation_sec: Optional[float] = None
    is_synthetic_dataset: bool
    created_at: datetime
    results_summary_json: Optional[Dict[str, Any]] = None

    class Config:
        from_attributes = True


class ExperimentDetailResponse(ExperimentResponse):
    results: List[ExperimentResultResponse] = []
