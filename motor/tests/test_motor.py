# -*- coding: utf-8 -*-
"""
Suite de pruebas automatizadas del Motor RiskIA (ETL, Optuna, CV,
Pruebas Estadísticas Robustas, Exportación .h5 y API Flask).
"""
import os
import sys
import time
import tempfile
import numpy as np
import tensorflow as tf

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Usar directorio temporal aislado para pruebas unitarias si no se especifica uno
TEST_MODELS_DIR = tempfile.mkdtemp(prefix="riskia_motor_test_")
os.environ["MODELS_DIR"] = TEST_MODELS_DIR
os.environ["SKIP_AUTO_BOOTSTRAP"] = "true"

from engine import config as cfg  # noqa: E402
from engine.etl import run_etl_pipeline, load_corpus_dataframe, RiskFeaturePreprocessor  # noqa: E402
from engine.models_pipeline import (  # noqa: E402
    run_optuna_optimization,
    run_cross_validation_and_export_h5,
    predict_single_risk,
)
from engine.statistical_tests import run_robust_statistical_suite  # noqa: E402
from app_flask import app as flask_app  # noqa: E402


def test_01_etl_corpus_balance_and_integrity():
    summary = run_etl_pipeline(include_db=False, seed=42)
    assert summary["status"] == "SUCCESS"
    assert summary["total_records"] == 120
    assert summary["enisa_mitre_records"] == 60
    assert summary["synthetic_records"] == 60
    assert summary["null_values_after_cleaning"] == 0
    assert summary["duration_ms"] < 5000

    df = load_corpus_dataframe()
    assert len(df) == 120
    assert set(df["human_level"].unique()) == {"Bajo", "Medio", "Alto", "Crítico"}
    assert (df["human_score"] == df["human_probability"] * df["human_impact"]).all()


def test_02_preprocessor_anti_leakage_and_json_roundtrip():
    df = load_corpus_dataframe()
    prep = RiskFeaturePreprocessor(random_state=42)
    X_fit = prep.fit_transform(df.iloc[:80])
    X_test = prep.transform(df.iloc[80:])
    assert X_fit.shape[0] == 80
    assert X_test.shape[0] == 40
    assert X_fit.shape[1] == X_test.shape[1] == 28

    json_path = os.path.join(TEST_MODELS_DIR, "prep_roundtrip.json")
    prep.save_json(json_path)
    prep_loaded = RiskFeaturePreprocessor.load_json(json_path)
    X_test_reloaded = prep_loaded.transform(df.iloc[80:])
    assert np.allclose(X_test, X_test_reloaded, atol=1e-5)


def test_03_statistical_suite_and_gate():
    folds_hyb = [0.92, 0.94, 0.91, 0.93, 0.95, 0.94, 0.90, 0.93, 0.92, 0.94]
    folds_dl = [0.87, 0.89, 0.86, 0.88, 0.90, 0.89, 0.85, 0.88, 0.87, 0.89]
    folds_rf = [0.76, 0.78, 0.75, 0.79, 0.77, 0.80, 0.74, 0.78, 0.76, 0.79]

    classic_name = cfg.MODEL_SPECS["classic"]["model"]
    dl_name = cfg.MODEL_SPECS["dl"]["model"]
    hyb_name = cfg.MODEL_SPECS["hybrid"]["model"]

    per_fold = {
        classic_name: {
            "kappa_w": folds_rf,
            "f1_score": folds_rf,
            "maes": [2.8] * 10,
            "concordance_pct": [21.0] * 10,
            "latency_ms": [2.5] * 10,
        },
        dl_name: {
            "kappa_w": folds_dl,
            "f1_score": folds_dl,
            "maes": [2.4] * 10,
            "concordance_pct": [24.0] * 10,
            "latency_ms": [0.5] * 10,
        },
        hyb_name: {
            "kappa_w": folds_hyb,
            "f1_score": folds_hyb,
            "maes": [1.5] * 10,
            "concordance_pct": [45.0] * 10,
            "latency_ms": [0.4] * 10,
        },
    }
    oof_errs = {
        classic_name: np.full(120, 2.8),
        dl_name: np.full(120, 2.4),
        hyb_name: np.full(120, 1.5),
    }
    summaries = [
        {"categoria": cfg.MODEL_SPECS["classic"]["categoria"], "model": classic_name, "kappa_w": 0.772, "f1_score": 0.772, "maes": 2.8, "concordance_pct": 21.0, "latency_mean_ms": 2.5},
        {"categoria": cfg.MODEL_SPECS["dl"]["categoria"], "model": dl_name, "kappa_w": 0.878, "f1_score": 0.878, "maes": 2.4, "concordance_pct": 24.0, "latency_mean_ms": 0.5},
        {"categoria": cfg.MODEL_SPECS["hybrid"]["categoria"], "model": hyb_name, "kappa_w": 0.928, "f1_score": 0.928, "maes": 1.5, "concordance_pct": 45.0, "latency_mean_ms": 0.4},
    ]

    report = run_robust_statistical_suite(
        per_fold_records=per_fold,
        oof_sample_abs_errors=oof_errs,
        model_summaries=summaries,
        exportable_models=cfg.EXPORTABLE_MODEL_NAMES,
    )
    assert report["tests_applied_count"] == 4
    assert len(report["statistical_tests_summary"]) == 4
    assert report["friedman_omnibus"]["kappa_w"]["significant_alpha_05"] is True
    assert report["export_gate"]["passed"] is True
    assert report["best_overall_model"] == hyb_name
    assert report["best_overall_category"] == "Modelo Híbrido"
    assert report["most_efficient_model"] == hyb_name
    assert "CONCLUSIÓN ESTADÍSTICA" in report["final_conclusion"]
    assert "Modelo Híbrido" in report["final_conclusion"]
    assert isinstance(report.get("best_model_interpretation"), str) and report["best_model_interpretation"].strip()
    assert "Modelo Híbrido" in report["best_model_interpretation"]
    assert hyb_name in report["best_model_interpretation"]
    assert isinstance(report.get("statistical_tests_interpretation"), str) and report["statistical_tests_interpretation"].strip()
    assert "Friedman" in report["statistical_tests_interpretation"]
    assert "Wilcoxon" in report["statistical_tests_interpretation"]
    assert len(report["pairwise_kappa_w"]) == 2
    assert all("cohen_d" in row and "t_student_p_two_sided" in row and "wilcoxon_p_two_sided" in row for row in report["pairwise_kappa_w"])
    assert all("categoria" in row for row in report["model_ranking"])


def test_04_optuna_cv_stats_and_h5_export():
    df = load_corpus_dataframe()
    opt_res = run_optuna_optimization(df=df, n_trials=4, max_epochs_per_trial=20)
    assert opt_res["status"] == "SUCCESS"
    assert "learning_rate" in opt_res["best_params"]
    assert opt_res["best_cv_kappa_w"] >= 0.0

    cv_export = run_cross_validation_and_export_h5(
        df=df,
        best_params=opt_res["best_params"],
        n_splits=5,
        n_repeats=2,
        max_epochs=35,
        require_statistical_gate=True,
    )
    cv_summary = cv_export["cv_summary"]
    assert cv_summary["schema_version"] == cfg.ARTIFACTS_SCHEMA_VERSION
    assert "paper_benchmarks" not in cv_summary
    assert len(cv_summary["live_models"]) == 3
    assert {m["categoria"] for m in cv_summary["live_models"]} == {
        "Modelo Clásico",
        "Modelo de IA (Deep Learning)",
        "Modelo Híbrido",
    }
    assert "statistical_tests" in cv_summary
    assert "friedman_omnibus" in cv_summary["statistical_tests"]
    assert "pairwise_kappa_w" in cv_summary["statistical_tests"]
    assert str(cv_summary["statistical_tests"].get("best_model_interpretation", "")).strip()
    assert str(cv_summary["statistical_tests"].get("statistical_tests_interpretation", "")).strip()

    # Si el gate aprobó automáticamente, el .h5 debe haberse exportado
    if cv_summary["h5_exported"]:
        meta = cv_export["metadata"]
        assert meta["schema_version"] == cfg.ARTIFACTS_SCHEMA_VERSION
        assert os.path.exists(cfg.H5_MODEL_PATH)
        assert os.path.exists(cfg.PREPROCESSOR_PATH)
        assert meta["h5_size_kb"] > 0
        assert len(meta["h5_sha256"]) == 64
        assert "statistical_validation" in meta
        assert str(meta["statistical_validation"].get("best_model_interpretation", "")).strip()
        assert str(meta["statistical_validation"].get("statistical_tests_interpretation", "")).strip()

        loaded = tf.keras.models.load_model(cfg.H5_MODEL_PATH, compile=False)
        assert loaded is not None

        pred = predict_single_risk({
            "asset_name": "Base de datos transaccional",
            "asset_classification": "Crítica/Restringida",
            "confidentiality": 5,
            "integrity": 5,
            "availability": 5,
            "threat_name": "T1078 Valid Accounts (Ransomware)",
            "threat_source": "Externa",
            "vulnerability_name": "Credenciales por defecto sin parchar",
            "vulnerability_severity": "Crítica",
            "existing_controls": "Ninguno documentado",
            "scenario": "Explotación directa de ransomware con cifrado masivo.",
            "consequences": "Parálisis total y fuga PII.",
        })
        assert 1 <= pred["estimated_probability"] <= 5
        assert 1 <= pred["estimated_impact"] <= 5
        assert pred["calculated_score"] == pred["estimated_probability"] * pred["estimated_impact"]
        assert pred["risk_level"] in {"Bajo", "Medio", "Alto", "Crítico"}


def test_05_flask_api_endpoints_and_async_jobs():
    client = flask_app.test_client()

    r_health = client.get("/health")
    assert r_health.status_code == 200

    r_job = client.post("/api/motor/jobs/start", json={"task": "etl", "params": {"include_db": False}})
    assert r_job.status_code == 202
    job_id = r_job.get_json()["job_id"]

    job_data = None
    for _ in range(30):
        r_poll = client.get(f"/api/motor/jobs/{job_id}")
        assert r_poll.status_code == 200
        job_data = r_poll.get_json()
        if job_data["status"] in {"COMPLETED", "FAILED"}:
            break
        time.sleep(0.1)

    assert job_data is not None and job_data["status"] == "COMPLETED"

    r_status = client.get("/api/motor/status")
    assert r_status.status_code == 200

    if os.path.exists(cfg.H5_MODEL_PATH):
        r_pred = client.post("/api/motor/predict", json={
            "asset_name": "Sensor IoT",
            "asset_classification": "Público",
            "confidentiality": 1,
            "integrity": 2,
            "availability": 2,
            "threat_source": "Interna",
            "vulnerability_severity": "Baja",
            "existing_controls": "WAF, MFA, segmentación VLAN",
            "scenario": "Escaneo de puertos en red aislada.",
            "consequences": "Sin impacto operativo.",
        })
        assert r_pred.status_code == 200
        pred_data = r_pred.get_json()
        assert pred_data["calculated_score"] == pred_data["estimated_probability"] * pred_data["estimated_impact"]

        r_dl = client.get("/api/motor/model/download")
        assert r_dl.status_code == 200
        assert len(r_dl.data) > 1000
