"""Analytics, Dashboard KPIs and Scientific Visualizations schemas."""
from typing import List, Dict, Any, Optional
from pydantic import BaseModel


class DashboardKPIs(BaseModel):
    total_risks: int
    risks_by_criticality: Dict[str, int]
    risks_pending_validation: int
    active_critical_risks: int
    pending_treatments: int
    overdue_treatments: int
    completed_treatment_rate: float
    avg_validation_duration_seconds: float
    ai_acceptance_rate: float
    avg_residual_reduction: float


class HeatmapCell(BaseModel):
    probability: int  # 1..5
    impact: int       # 1..5
    score: int        # P * I
    level: str        # Bajo, Medio, Alto, Crítico
    count: int
    risk_ids: List[str] = []
    risk_codes: List[str] = []


class CriticalityDistributionItem(BaseModel):
    level: str
    count: int
    percentage: float
    color: str


class AiVsHumanItem(BaseModel):
    risk_id: str
    risk_code: str
    ai_prob: int
    ai_impact: int
    ai_score: int
    ai_level: str
    human_prob: int
    human_impact: int
    human_score: int
    human_level: str
    status: str  # Concordante, Modificado, Rechazado
    modification_reason: Optional[str] = None


class InherentVsResidualItem(BaseModel):
    risk_id: str
    risk_code: str
    risk_name: str
    inherent_score: int
    inherent_level: str
    residual_score: int
    residual_level: str
    score_reduction: int
    percentage_reduction: float


class RiskEvolutionItem(BaseModel):
    period: str  # Month or Date
    low_count: int
    medium_count: int
    high_count: int
    critical_count: int
    total_score: int


class TreatmentComplianceItem(BaseModel):
    status: str
    count: int
    percentage: float
    owner_distribution: Dict[str, int] = {}


# Table Analytical Schemas (6 Mandatory Tables)
class Table1InventoryItem(BaseModel):
    risk_code: str
    risk_name: str
    asset_name: str
    asset_category: str
    threat_name: str
    vulnerability_name: str
    department: str
    status: str
    current_level: str
    current_score: int


class Table2AIAssessmentsItem(BaseModel):
    risk_code: str
    risk_name: str
    estimated_prob: int
    estimated_impact: int
    calculated_score: int
    risk_level: str
    confidence_score: float
    uncertainty_flag: bool
    suggested_treatment: str
    model_name: str
    evaluated_at: str


class Table3ComparisonItem(BaseModel):
    risk_code: str
    risk_name: str
    ai_prob: int
    ai_impact: int
    ai_score: int
    human_prob: int
    human_impact: int
    human_score: int
    decision: str
    abs_score_diff: int
    modification_reason: Optional[str]
    validator_name: Optional[str]
    validated_at: str


class Table4TreatmentsItem(BaseModel):
    risk_code: str
    treatment_title: str
    strategy: str
    owner: str
    progress_percent: int
    status: str
    due_date: str
    is_overdue: bool
    budget: float


class Table5InherentResidualItem(BaseModel):
    risk_code: str
    risk_name: str
    asset_name: str
    inherent_score: int
    inherent_level: str
    residual_score: Optional[int]
    residual_level: Optional[str]
    delta_score: Optional[int]
    effectiveness_pct: Optional[float]


class Table6PerformanceKPIItem(BaseModel):
    metric_code: str
    metric_name: str
    target_value: str
    current_value: str
    status: str
    interpretation: str
