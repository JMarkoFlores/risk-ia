# -*- coding: utf-8 -*-
"""
Bootstrap inteligente del Motor RiskIA al iniciar el contenedor Docker.
Si no existen los artefactos o pertenecen a una versión anterior sin la suite de
4 pruebas estadísticas robustas y conclusión final (schema_version < 2),
ejecuta el pipeline rápido y validado (ETL -> Optuna -> CV 5x3 + 4 Pruebas -> .h5)
y sincroniza automáticamente con el Backend.
"""
import json
import logging
import os

import requests

from engine.config import (
    ARTIFACTS_SCHEMA_VERSION,
    BACKEND_URL,
    CV_RESULTS_PATH,
    H5_MODEL_PATH,
    METADATA_PATH,
    MODEL_SPECS,
    MODELS_DIR,
    PREPROCESSOR_PATH,
)
from engine.models_pipeline import run_full_pipeline

logging.basicConfig(level=logging.INFO, format="[RiskIA-Motor] %(asctime)s %(levelname)s: %(message)s")
logger = logging.getLogger(__name__)


def artifacts_are_up_to_date() -> bool:
    """Verifica que existan .h5, preprocesador y resultados CV con schema_version actual."""
    required = (H5_MODEL_PATH, PREPROCESSOR_PATH, CV_RESULTS_PATH, METADATA_PATH)
    if not all(os.path.exists(p) for p in required):
        return False
    try:
        with open(CV_RESULTS_PATH, "r", encoding="utf-8") as f:
            cv_data = json.load(f)
        with open(METADATA_PATH, "r", encoding="utf-8") as f:
            meta_data = json.load(f)
        cv_ver = int(cv_data.get("schema_version", 0))
        meta_ver = int(meta_data.get("schema_version", 0))
        stats = cv_data.get("statistical_tests", {})
        meta_stats = meta_data.get("statistical_validation", {})
        has_summary = bool(stats.get("statistical_tests_summary"))
        has_conclusion = bool(stats.get("final_conclusion"))
        has_cv_interps = bool(
            str(stats.get("best_model_interpretation", "")).strip()
            and str(stats.get("statistical_tests_interpretation", "")).strip()
        )
        has_meta_interps = bool(
            str(meta_stats.get("best_model_interpretation", "")).strip()
            and str(meta_stats.get("statistical_tests_interpretation", "")).strip()
        )
        expected_categories = {spec["categoria"] for spec in MODEL_SPECS.values()}
        live_models = cv_data.get("live_models", [])
        has_valid_real_models = (
            not cv_data.get("paper_benchmarks")
            and len(live_models) == len(MODEL_SPECS)
            and {m.get("categoria") for m in live_models} == expected_categories
        )
        return (
            cv_ver >= ARTIFACTS_SCHEMA_VERSION
            and meta_ver >= ARTIFACTS_SCHEMA_VERSION
            and has_summary
            and has_conclusion
            and has_cv_interps
            and has_meta_interps
            and has_valid_real_models
        )
    except Exception:
        return False


def ensure_initial_h5_model():
    os.makedirs(MODELS_DIR, exist_ok=True)
    if artifacts_are_up_to_date():
        logger.info(f"Artefactos v{ARTIFACTS_SCHEMA_VERSION} listos en {MODELS_DIR}. Omitiendo reentrenamiento inicial.")
        return

    logger.info(
        "Artefactos .h5 o pruebas estadísticas faltantes/desactualizados. "
        "Ejecutando pipeline completo (ETL + Optuna + CV 5x3 + 4 Pruebas Estadísticas + Exportación .h5)..."
    )
    res = run_full_pipeline(
        include_db=False,
        n_trials=10,
        n_splits=5,
        n_repeats=3,
        max_epochs=60,
        max_epochs_per_trial=30,
        require_statistical_gate=True,
    )
    meta = res.get("metadata")
    if not meta:
        logger.warning("Pipeline ejecutado, pero el gate estadístico bloqueó la exportación automática de .h5.")
        return

    logger.info(
        f"Modelo .h5 exportado tras aprobar pruebas estadísticas: {meta['h5_path']} "
        f"({meta['h5_size_kb']} KB, κw={meta['cv_metrics']['kappa_w']}, "
        f"ganador={meta['statistical_validation']['best_overall_model']})"
    )
    try:
        requests.post(f"{BACKEND_URL}/api/assessments/h5-reload", timeout=5)
    except Exception:
        pass


if __name__ == "__main__":
    ensure_initial_h5_model()
