export interface User {
  id: string;
  username: string;
  email: string;
  full_name: string;
  department?: string;
  position?: string;
  is_active: boolean;
  is_superuser: boolean;
  roles: { id: string; name: string; is_system: boolean }[];
  created_at: string;
}

export interface Asset {
  id: string;
  code: string;
  name: string;
  description?: string;
  category: string;
  owner: string;
  department: string;
  location: string;
  classification: string;
  confidentiality: number;
  integrity: number;
  availability: number;
  status: string;
  created_at: string;
}

export interface ThreatCategory {
  id: string;
  code: string;
  name: string;
  description?: string;
}

export interface Threat {
  id: string;
  code: string;
  name: string;
  description?: string;
  category_id?: string;
  category?: ThreatCategory;
  source_type: string;
  identification_source: string;
  is_active: boolean;
  risks_count?: number;
  created_at: string;
  updated_at?: string;
}

export interface VulnerabilityCategory {
  id: string;
  code: string;
  name: string;
  description?: string;
}

export interface Vulnerability {
  id: string;
  code: string;
  name: string;
  description?: string;
  category_id?: string;
  category?: VulnerabilityCategory;
  severity_level: string;
  asset_id?: string;
  asset?: { id: string; code: string; name: string; classification: string };
  cve_cwe_reference?: string;
  identification_source: string;
  is_active: boolean;
  risks_count?: number;
  created_at: string;
  updated_at?: string;
}

export interface ExistingControl {
  id: string;
  code: string;
  name: string;
  control_type: string;
  iso_standard: string;
  normative_reference?: string;
  objective?: string;
  responsible?: string;
  description?: string;
  is_custom: boolean;
  is_active: boolean;
  treatments_count?: number;
  created_at?: string;
  updated_at?: string;
}

export interface SimpleRiskRef {
  id: string;
  code: string;
  name: string;
  department: string;
  status: string;
}

export interface SimpleTreatmentRef {
  id: string;
  title: string;
  strategy: string;
  status: string;
}

export interface Risk {
  id: string;
  code: string;
  name: string;
  description: string;
  asset_id: string;
  threat_id: string;
  vulnerability_id: string;
  scenario: string;
  consequences: string;
  existing_controls?: string;
  department: string;
  owner_id?: string;
  status: string;
  current_score?: number;
  current_level?: string;
  has_ai_assessment: boolean;
  is_human_validated: boolean;
  asset?: Asset;
  threat?: Threat;
  vulnerability?: Vulnerability;
  created_at: string;
}

export interface AIAssessment {
  id: string;
  assessment_id: string;
  estimated_probability: number;
  estimated_impact: number;
  calculated_score: number;
  risk_level: string;
  confidence_score: number;
  uncertainty_flag: boolean;
  needs_human_review: boolean;
  factors_json?: string[];
  evidences_considered?: string[];
  justification: string;
  suggested_treatment: string;
  recommended_controls?: string[];
  model_name: string;
  provider_type?: string;
  execution_id?: string;
  inference_status?: string;
  is_demo_mode?: boolean;
  prompt_version: string;
  rubric_version: string;
  evaluation_duration_ms: number;
  created_at: string;
}

export interface AIAssessmentListItem {
  assessment_id: string;
  risk_id: string;
  risk_code: string;
  risk_name: string;
  asset_name: string;
  asset_classification: string;
  evaluation_date?: string;
  model_name: string;
  provider_type: string;
  estimated_probability?: number;
  estimated_impact?: number;
  calculated_score?: number;
  risk_level?: string;
  inference_status: string; // No evaluado, En cola, Procesando, Completado, Error
  validation_status: string; // PENDIENTE, EN_REVISION, APROBADA, MODIFICADA_Y_APROBADA, RECHAZADA, REEVALUACION_SOLICITADA
  assessment_cycle: number;
  is_demo_mode: boolean;
  confidence_score?: number;
  suggested_treatment?: string;
}

export interface AIAssessmentDetailedModal {
  risk_id: string;
  risk_code: string;
  risk_name: string;
  asset_name: string;
  asset_classification: string;
  cia_ratings: { confidentiality: number; integrity: number; availability: number };
  threat_name: string;
  threat_source: string;
  vulnerability_name: string;
  vulnerability_severity: string;
  scenario: string;
  consequences: string;
  existing_controls?: string;
  assessment_id: string;
  assessment_cycle: number;
  estimated_probability: number;
  estimated_impact: number;
  calculated_score: number;
  risk_level: string;
  confidence_score: number;
  uncertainty_flag: boolean;
  justification: string;
  factors_considered: string[];
  evidences_considered: string[];
  suggested_treatment: string;
  recommended_controls: string[];
  model_name: string;
  provider_type: string;
  execution_id: string;
  prompt_version: string;
  rubric_version: string;
  evaluation_duration_ms: number;
  created_at: string;
  is_demo_mode: boolean;
  inference_status: string;
  validation_status: string;
}

export interface HumanValidation {
  id: string;
  assessment_id: string;
  decision: string;
  validated_probability: number;
  validated_impact: number;
  validated_score: number;
  validated_level: string;
  suggested_treatment?: string;
  is_modified: boolean;
  modification_reason?: string;
  rejection_reason?: string;
  validator_name?: string;
  validated_at: string;
  rubric_version: string;
  model_version: string;
}

export interface ValidationListItem {
  assessment_id: string;
  risk_id: string;
  risk_code: string;
  risk_name: string;
  ai_evaluation_date?: string;
  ai_score?: number;
  ai_level?: string;
  ai_probability?: number;
  ai_impact?: number;
  human_score?: number;
  human_level?: string;
  human_probability?: number;
  human_impact?: number;
  validation_status: string; // PENDIENTE, EN_REVISION, APROBADA, MODIFICADA_Y_APROBADA, RECHAZADA, REEVALUACION_SOLICITADA
  validator_name?: string;
  decision_date?: string;
  cycle: number;
  model_name?: string;
  modification_reason?: string;
  rejection_reason?: string;
  suggested_treatment?: string;
}

export interface RiskAssessmentDetail {
  id: string;
  risk_id: string;
  assessment_cycle: number;
  status: string;
  inference_status?: string;
  validation_status?: string;
  execution_id?: string;
  created_at: string;
  ai_assessment?: AIAssessment;
  human_validation?: HumanValidation;
}

export interface TreatmentAction {
  id: string;
  title: string;
  description?: string;
  assigned_to?: string;
  due_date?: string;
  is_completed: number;
}

export interface TreatmentProgress {
  id: string;
  progress_percent: number;
  notes: string;
  evidence_url?: string;
  recorded_at: string;
}

export interface RiskTreatment {
  id: string;
  risk_id: string;
  risk_code?: string;
  risk_name?: string;
  strategy: string;
  title: string;
  description: string;
  associated_controls?: string[];
  owner_id?: string;
  owner_name?: string;
  start_date: string;
  due_date: string;
  estimated_budget: number;
  progress_percent: number;
  status: string;
  residual_probability?: number;
  residual_impact?: number;
  residual_score?: number;
  residual_level?: string;
  residual_justification?: string;
  created_at: string;
  actions: TreatmentAction[];
  progress_logs: TreatmentProgress[];
}

export interface DashboardKPIs {
  total_risks: number;
  risks_by_criticality: Record<string, number>;
  risks_pending_validation: number;
  active_critical_risks: number;
  pending_treatments: number;
  overdue_treatments: number;
  completed_treatment_rate: number;
  avg_validation_duration_seconds: number;
  ai_acceptance_rate: number;
  avg_residual_reduction: number;
}

export interface HeatmapCell {
  probability: number;
  impact: number;
  score: number;
  level: string;
  count: number;
  risk_ids: string[];
  risk_codes: string[];
}

export interface AiVsHumanItem {
  risk_id: string;
  risk_code: string;
  ai_prob: number;
  ai_impact: number;
  ai_score: number;
  ai_level: string;
  human_prob: number;
  human_impact: number;
  human_score: number;
  human_level: string;
  status: string;
  modification_reason?: string;
}

export interface RubricResponse {
  id: string;
  version: string;
  name: string;
  description?: string;
  is_active: boolean;
  criteria_json: {
    probability?: Record<string, string>;
    impact?: Record<string, string>;
    [key: string]: any;
  };
  created_at: string;
}

export interface AIStatusInfo {
  default_provider: string;
  model_name: string;
  is_real_inference: boolean;
  mode: string;
  status_label: string;
  langflow_connected: boolean;
  openai_configured: boolean;
  groq_configured: boolean;
  ollama_connected: boolean;
  h5_model_loaded?: boolean;
  h5_model_version?: string;
  h5_kappa_w?: number;
  motor_connected?: boolean;
  details: string;
}

export interface H5StatusInfo {
  h5_loaded: boolean;
  h5_exists: boolean;
  h5_path: string;
  models_dir?: string;
  model_version?: string;
  model_label?: string;
  model_category?: string;
  h5_sha256?: string;
  h5_size_kb?: number;
  framework?: string;
  cv_status?: string;
  motor_connected: boolean;
  motor_error?: string | null;
  last_error?: string | null;
  bootstrap_status?: {
    state?: string;
    message?: string;
    error?: string | null;
    started_at?: string;
    finished_at?: string;
  };
  live_models?: Array<{
    categoria?: string;
    model: string;
    source: string;
    precision: number;
    recall: number;
    f1_score: number;
    concordance_pct: number;
    kappa_w: number;
    kappa_ci?: string;
    maes: number;
    latency_ms: string;
    latency_mean_ms?: number;
  }>;
  cv_metrics?: {
    kappa_w?: number;
    concordance_pct?: number;
    maes?: number;
    f1_score?: number;
    latency_mean_ms?: number;
  };
  statistical_validation?: {
    tests_applied_count?: number;
    best_overall_model?: string;
    best_overall_category?: string;
    most_efficient_model?: string;
    most_efficient_category?: string;
    best_model_interpretation?: string;
    statistical_tests_interpretation?: string;
    final_conclusion?: string;
    scientific_conclusion?: string;
    statistical_tests_summary?: Array<{
      test_number: string;
      test_name: string;
      purpose?: string;
      statistic_summary: string;
      p_value_summary: string;
      supports_winner: boolean;
      interpretation: string;
    }>;
    model_ranking?: Array<{
      rank: number;
      categoria?: string;
      model: string;
      kappa_w: number;
      f1_score: number;
      maes: number;
      concordance_pct: number;
      latency_mean_ms: number;
      efficiency_index: number;
    }>;
    export_gate?: {
      passed?: boolean;
      verdict?: string;
      best_is_candidate?: boolean;
      min_kappa_met?: boolean;
      significant_vs_competitor?: boolean;
      effect_vs_competitor?: boolean;
    };
  };
}

export interface ScientificValidationMetrics {
  total_evaluations: number;
  total_pending: number;
  total_in_review: number;
  total_approved: number;
  total_modified: number;
  total_rejected: number;
  total_reevaluation: number;
  acceptance_rate_percent: number;
  modification_rate_percent: number;
  rejection_rate_percent: number;
  reevaluation_rate_percent: number;
  mae_probability: number;
  mae_impact: number;
  mean_score_divergence: number;
  avg_validation_duration_seconds: number;
}

export interface Experiment {
  id: string;
  code: string;
  title: string;
  objective: string;
  model_used: string;
  dataset_name: string;
  sample_count: number;
  concordance_rate: number;
  weighted_kappa: number;
  mae_probability: number;
  mae_impact: number;
  mae_score: number;
  acceptance_rate: number;
  modification_rate: number;
  avg_evaluation_latency_ms: number;
  is_synthetic_dataset: boolean;
  created_at: string;
}

export interface AuditLog {
  id: string;
  timestamp: string;
  username: string;
  role_name?: string;
  module: string;
  action: string;
  entity_name?: string;
  entity_id?: string;
  ip_address?: string;
  operation_result: string;
  details_json?: any;
}
