"""Risk schemas."""
from datetime import datetime
from typing import Optional, List, Any
from pydantic import BaseModel, Field
from app.schemas.asset import AssetResponse
from app.schemas.threat_vuln import ThreatResponse, VulnerabilityResponse


class RiskBase(BaseModel):
    code: str = Field(..., max_length=50)
    name: str = Field(..., max_length=200)
    description: str
    asset_id: str
    threat_id: str
    vulnerability_id: str
    scenario: str
    consequences: str
    existing_controls: Optional[str] = None
    department: str = Field(..., max_length=100)
    owner_id: Optional[str] = None
    status: Optional[str] = "Pendiente de Evaluación"


class RiskCreate(RiskBase):
    pass


class RiskUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    asset_id: Optional[str] = None
    threat_id: Optional[str] = None
    vulnerability_id: Optional[str] = None
    scenario: Optional[str] = None
    consequences: Optional[str] = None
    existing_controls: Optional[str] = None
    department: Optional[str] = None
    owner_id: Optional[str] = None
    status: Optional[str] = None


class RiskEvidenceResponse(BaseModel):
    id: str
    filename: str
    filepath: str
    file_type: Optional[str] = None
    file_size_bytes: Optional[str] = None
    description: Optional[str] = None
    uploaded_at: datetime

    class Config:
        from_attributes = True


class RiskResponse(RiskBase):
    id: str
    identification_date: datetime
    created_at: datetime
    updated_at: datetime
    asset: Optional[AssetResponse] = None
    threat: Optional[ThreatResponse] = None
    vulnerability: Optional[VulnerabilityResponse] = None
    evidences: List[RiskEvidenceResponse] = []
    
    # Calculated assessment summary
    current_score: Optional[int] = None
    current_level: Optional[str] = None
    has_ai_assessment: bool = False
    is_human_validated: bool = False

    class Config:
        from_attributes = True


class RiskListFilter(BaseModel):
    department: Optional[str] = None
    status: Optional[str] = None
    owner_id: Optional[str] = None
    search: Optional[str] = None
    skip: int = 0
    limit: int = 50
