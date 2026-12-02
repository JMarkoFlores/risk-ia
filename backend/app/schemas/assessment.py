"""Assessment and Human Validation schemas (Modules 5 & 6)."""
from datetime import datetime
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, ConfigDict, Field


class AIAssessmentOutput(BaseModel):
    """Structured Pydantic schema enforced for LLM output."""
    estimated_probability: int = Field(ge=1, le=5, description="Estimación de probabilidad entre 1 y 5 según la rúbrica")
    estimated_impact: int = Field(ge=1, le=5, description="Estimación de impacto entre 1 y 5 según la rúbrica")
    confidence_score: float = Field(ge=0.0, le=1.0, description="Grado de certeza o confianza en la estimación (0.0 a 1.0)")
    uncertainty_flag: bool = Field(description="True si la información es escasa o ambigua y existe alta incertidumbre")
    needs_human_review: bool = Field(default=True, description="Siempre True en apoyo a la decisión humana")
    factors_considered: List[str] = Field(description="Factores específicos del activo, amenaza y vulnerabilidad analizados")
    evidences_considered: List[str] = Field(description="Evidencias documentales o técnicas tomadas en cuenta")
    justification: str = Field(description="Justificación detallada y estructurada basada en la rúbrica")
    suggested_treatment: str = Field(description="Estrategia sugerida: Evitar, Mitigar, Transferir o Aceptar")
    recommended_controls: List[str] = Field(description="Lista de controles sugeridos ISO/IEC 27001 / NIST")


class AIAssessmentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    assessment_id: str
    estimated_probability: int
    estimated_impact: int
    calculated_score: int
    risk_level: str
    confidence_score: float
    uncertainty_flag: bool
    needs_human_review: bool
    factors_json: Optional[Any] = None
    evidences_considered: Optional[Any] = None
    justification: str
    suggested_treatment: str
    recommended_controls: Optional[Any] = None
    model_name: str
    provider_type: Optional[str] = "mock"
    execution_id: Optional[str] = None
    inference_status: Optional[str] = "Completado"
    is_demo_mode: Optional[bool] = False
    prompt_version: str
    rubric_version: str
    evaluation_duration_ms: int
    created_at: datetime


class AIAssessmentListItemResponse(BaseModel):
    """Row model for the dedicated AI Assessments table."""
    model_config = ConfigDict(from_attributes=True)
    assessment_id: str
    risk_id: str
    risk_code: str
    risk_name: str
    asset_name: str
    asset_classification: str
    evaluation_date: Optional[datetime] = None
    model_name: str
    provider_type: str
    estimated_probability: Optional[int] = None
    estimated_impact: Optional[int] = None
    calculated_score: Optional[int] = None
    risk_level: Optional[str] = None
    inference_status: str  # No evaluado, En cola, Procesando, Completado, Error
    validation_status: str  # PENDIENTE, EN_REVISION, APROBADA, MODIFICADA_Y_APROBADA, RECHAZADA, REEVALUACION_SOLICITADA
    assessment_cycle: int
    is_demo_mode: bool = False
    confidence_score: Optional[float] = None
    suggested_treatment: Optional[str] = None


class AIAssessmentDetailedModalResponse(BaseModel):
    """Detailed result modal view with full risk context, AI results, and technical metadata."""
    # Risk info
    risk_id: str
    risk_code: str
    risk_name: str
    asset_name: str
    asset_classification: str
    cia_ratings: Dict[str, int]
    threat_name: str
    threat_source: str
    vulnerability_name: str
    vulnerability_severity: str
    scenario: str
    consequences: str
    existing_controls: Optional[str] = None

    # AI Results
    assessment_id: str
    assessment_cycle: int
    estimated_probability: int
    estimated_impact: int
    calculated_score: int
    risk_level: str
    confidence_score: float
    uncertainty_flag: bool
    justification: str
    factors_considered: List[str]
    evidences_considered: List[str]
    suggested_treatment: str
    recommended_controls: List[str]

    # Technical Metadata
    model_name: str
    provider_type: str
    execution_id: str
    prompt_version: str
    rubric_version: str
    evaluation_duration_ms: int
    created_at: datetime
    is_demo_mode: bool
    inference_status: str
    validation_status: str


class HumanValidationCreate(BaseModel):
    decision: str = Field(..., description="APROBADA, MODIFICADA_Y_APROBADA, RECHAZADA, REEVALUACION_SOLICITADA (o Aceptada, Modificada)")
    validated_probability: Optional[int] = Field(None, ge=1, le=5)
    validated_impact: Optional[int] = Field(None, ge=1, le=5)
    suggested_treatment: Optional[str] = None
    modification_reason: Optional[str] = Field(None, description="Obligatorio si se modifican los valores propuestos")
    rejection_reason: Optional[str] = Field(None, description="Obligatorio si la decisión es RECHAZADA o REEVALUACION_SOLICITADA")
    duration_seconds: Optional[int] = 0


class HumanValidationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    assessment_id: str
    decision: str
    validated_probability: int
    validated_impact: int
    validated_score: int
    validated_level: str
    suggested_treatment: Optional[str] = None
    is_modified: bool
    modification_reason: Optional[str] = None
    rejection_reason: Optional[str] = None
    validated_by_id: Optional[str] = None
    validator_name: Optional[str] = None
    validated_at: datetime
    rubric_version: str
    model_version: str


class ValidationListItemResponse(BaseModel):
    """Standard row representation for both Pending Validations and Validation History."""
    assessment_id: str
    risk_id: str
    risk_code: str
    risk_name: str
    ai_evaluation_date: Optional[datetime] = None
    ai_score: Optional[int] = None
    ai_level: Optional[str] = None
    ai_probability: Optional[int] = None
    ai_impact: Optional[int] = None
    human_score: Optional[int] = None
    human_level: Optional[str] = None
    human_probability: Optional[int] = None
    human_impact: Optional[int] = None
    validation_status: str  # PENDIENTE, EN_REVISION, APROBADA, MODIFICADA_Y_APROBADA, RECHAZADA, REEVALUACION_SOLICITADA
    validator_name: Optional[str] = None
    decision_date: Optional[datetime] = None
    cycle: int = 1
    model_name: Optional[str] = None
    modification_reason: Optional[str] = None
    rejection_reason: Optional[str] = None
    suggested_treatment: Optional[str] = None


class RiskAssessmentDetailResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    risk_id: str
    assessment_cycle: int
    status: str
    inference_status: Optional[str] = "Completado"
    validation_status: Optional[str] = "PENDIENTE"
    execution_id: Optional[str] = None
    created_at: datetime
    ai_assessment: Optional[AIAssessmentResponse] = None
    human_validation: Optional[HumanValidationResponse] = None


class RubricResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    version: str
    name: str
    description: Optional[str] = None
    is_active: bool
    criteria_json: Dict[str, Any]
    created_at: datetime


class AIStatusResponse(BaseModel):
    default_provider: str
    model_name: str
    is_real_inference: bool
    mode: str
    status_label: str
    langflow_connected: bool
    openai_configured: bool
    groq_configured: bool
    ollama_connected: bool
    h5_model_loaded: bool = False
    h5_model_version: Optional[str] = None
    h5_kappa_w: Optional[float] = None
    motor_connected: bool = False
    details: str


class ScientificValidationMetricsResponse(BaseModel):
    total_evaluations: int
    total_pending: int
    total_in_review: int
    total_approved: int
    total_modified: int
    total_rejected: int
    total_reevaluation: int
    acceptance_rate_percent: float
    modification_rate_percent: float
    rejection_rate_percent: float
    reevaluation_rate_percent: float
    mae_probability: float
    mae_impact: float
    mean_score_divergence: float
    avg_validation_duration_seconds: float
