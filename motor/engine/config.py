# -*- coding: utf-8 -*-
"""
Configuración central del Motor RiskIA (Flask + Streamlit).
Alineado estrictamente con las Tablas 1, 2 y 3 de articulo/RESULTADOS_PROMPTS.docx.
"""
import os
from dataclasses import dataclass, asdict
from typing import Dict, Any

MODELS_DIR = os.environ.get("MODELS_DIR", "/app/models")
ARTIFACTS_SCHEMA_VERSION = 4
H5_MODEL_PATH = os.path.join(MODELS_DIR, "riskia_model.h5")
PREPROCESSOR_PATH = os.path.join(MODELS_DIR, "riskia_preprocessor.json")
METADATA_PATH = os.path.join(MODELS_DIR, "riskia_model_metadata.json")
CORPUS_CSV_PATH = os.path.join(MODELS_DIR, "etl_corpus.csv")
ETL_SUMMARY_PATH = os.path.join(MODELS_DIR, "etl_summary.json")
CV_RESULTS_PATH = os.path.join(MODELS_DIR, "cv_verification_results.json")
OPTUNA_RESULTS_PATH = os.path.join(MODELS_DIR, "optuna_results.json")

DATABASE_URL = os.environ.get(
    "DATABASE_URL",
    "postgresql+psycopg2://riskia_admin:riskia_secure_password_2026@postgres:5432/riskia_db",
)
BACKEND_URL = os.environ.get("BACKEND_URL", "http://backend:8000")


@dataclass
class TrainingInitialParams:
    """Tabla 1: Parámetros iniciales configurados en el proceso de entrenamiento."""
    learning_rate: float = 3e-3
    batch_size: int = 32
    max_epochs: int = 80
    optimizer: str = "AdamW"
    beta_1: float = 0.9
    beta_2: float = 0.999
    weight_decay: float = 0.01
    early_stopping_patience: int = 10
    scheduler: str = "Cosine Annealing"
    warmup_ratio: float = 0.10
    gradient_clip_norm: float = 1.0
    random_seed: int = 42


@dataclass
class CrossValidationParams:
    """Tabla 2: Parámetros iniciales del protocolo de validación cruzada."""
    strategy: str = "Repeated Stratified K-Fold"
    n_splits: int = 5
    n_repeats: int = 3
    shuffle: bool = True
    random_state: int = 42
    primary_metric: str = "Kappa Ponderado Cuadrático (κw)"
    secondary_metric: str = "Macro F1-Score"
    pipeline_isolation: str = "Pipeline estricto (anti data leakage)"


@dataclass
class HyperparameterSearchParams:
    """Tabla 3: Parámetros iniciales de optimización de hiperparámetros (Optuna TPE)."""
    algorithm: str = "Optimización Bayesiana (TPE)"
    n_trials: int = 20
    n_startup_trials: int = 6
    acquisition_function: str = "Expected Improvement (EI, ξ=0.01)"
    pruner: str = "MedianPruner"
    objective_metric: str = "Maximizar κw de CV"
    lr_min: float = 2e-4
    lr_max: float = 2e-2
    l2_min: float = 1e-5
    l2_max: float = 5e-2
    dropout_min: float = 0.05
    dropout_max: float = 0.40
    llm_temp_min: float = 0.00
    llm_temp_max: float = 0.70


# Niveles de criticidad determinista ISO/IEC 27005:2022
RISK_LEVEL_THRESHOLDS = [
    ("Bajo", 1, 4, "#10b981"),
    ("Medio", 5, 9, "#f59e0b"),
    ("Alto", 10, 16, "#f97316"),
    ("Crítico", 17, 25, "#ef4444"),
]

# Catálogo oficial de las 3 categorías reales evaluadas en el pipeline (1 vs 1 vs 1)
MODEL_SPECS: Dict[str, Dict[str, str]] = {
    "classic": {
        "model": "Random Forest (Optimizado)",
        "categoria": "Modelo Clásico",
    },
    "dl": {
        "model": "Red Neuronal Profunda (Keras)",
        "categoria": "Modelo de IA (Deep Learning)",
    },
    "hybrid": {
        "model": "Modelo Híbrido Neuro-Simbólico (.h5 Keras)",
        "categoria": "Modelo Híbrido",
    },
}

EXPORTABLE_MODEL_NAMES = [
    MODEL_SPECS["hybrid"]["model"],
    MODEL_SPECS["dl"]["model"],
]


def deterministic_score_and_level(probability: int, impact: int) -> tuple[int, str]:
    """Cálculo algebraico determinista P × I ∈ [1, 25] y mapeo ordinal ISO 27005."""
    p = max(1, min(5, int(probability)))
    i = max(1, min(5, int(impact)))
    score = p * i
    for name, min_s, max_s, _ in RISK_LEVEL_THRESHOLDS:
        if min_s <= score <= max_s:
            return score, name
    return score, "Crítico"


def score_to_ordinal_level(score: int) -> int:
    """Mapea score 1..25 a clase ordinal 0..3 (Bajo=0, Medio=1, Alto=2, Crítico=3)."""
    if score <= 4:
        return 0
    if score <= 9:
        return 1
    if score <= 16:
        return 2
    return 3


def get_initial_protocol_summary() -> Dict[str, Any]:
    """Devuelve la configuración inicial completa de las Tablas 1, 2 y 3."""
    return {
        "training_params": asdict(TrainingInitialParams()),
        "cv_params": asdict(CrossValidationParams()),
        "hyperparameter_search": asdict(HyperparameterSearchParams()),
    }
