"""Treatment and Action schemas."""
from datetime import datetime
from typing import Optional, List, Any
from pydantic import BaseModel, Field


class TreatmentActionCreate(BaseModel):
    title: str = Field(..., max_length=200)
    description: Optional[str] = None
    assigned_to: Optional[str] = None
    due_date: Optional[datetime] = None


class TreatmentActionResponse(BaseModel):
    id: str
    treatment_id: str
    title: str
    description: Optional[str] = None
    assigned_to: Optional[str] = None
    due_date: Optional[datetime] = None
    is_completed: int
    completed_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class TreatmentProgressCreate(BaseModel):
    progress_percent: int = Field(ge=0, le=100)
    notes: str
    evidence_url: Optional[str] = None


class TreatmentProgressResponse(BaseModel):
    id: str
    treatment_id: str
    recorded_by_id: Optional[str] = None
    progress_percent: int
    notes: str
    evidence_url: Optional[str] = None
    recorded_at: datetime

    class Config:
        from_attributes = True


class TreatmentCreate(BaseModel):
    risk_id: str
    strategy: str = Field(..., description="Evitar, Mitigar, Transferir, Aceptar")
    title: str = Field(..., max_length=200)
    description: str
    associated_controls: Optional[List[str]] = []
    owner_id: Optional[str] = None
    start_date: datetime
    due_date: datetime
    estimated_budget: Optional[float] = 0.0
    actions: Optional[List[TreatmentActionCreate]] = []


class ResidualRiskUpdate(BaseModel):
    residual_probability: int = Field(ge=1, le=5)
    residual_impact: int = Field(ge=1, le=5)
    residual_justification: str


class TreatmentResponse(BaseModel):
    id: str
    risk_id: str
    risk_code: Optional[str] = None
    risk_name: Optional[str] = None
    strategy: str
    title: str
    description: str
    associated_controls: Optional[Any] = None
    owner_id: Optional[str] = None
    owner_name: Optional[str] = None
    start_date: datetime
    due_date: datetime
    estimated_budget: float
    progress_percent: int
    status: str
    residual_probability: Optional[int] = None
    residual_impact: Optional[int] = None
    residual_score: Optional[int] = None
    residual_level: Optional[str] = None
    residual_justification: Optional[str] = None
    closed_at: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime
    actions: List[TreatmentActionResponse] = []
    progress_logs: List[TreatmentProgressResponse] = []

    class Config:
        from_attributes = True
