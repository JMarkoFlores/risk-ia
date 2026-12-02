# -*- coding: utf-8 -*-
"""
API REST en Flask para el Motor ML/DL RiskIA.
Expone endpoints síncronos y asíncronos (jobs con progreso en vivo) para ETL,
Optimización Bayesiana (Optuna), Validación Cruzada, Pruebas Estadísticas Robustas,
Exportación condicional de modelo .h5 e Inferencia en tiempo real.
"""
import json
import os
import threading
import time
import uuid
from datetime import datetime, timezone
from typing import Any, Dict

from flask import Flask, jsonify, request, send_file
from flask_cors import CORS

from engine.config import (
    CV_RESULTS_PATH,
    ETL_SUMMARY_PATH,
    H5_MODEL_PATH,
    METADATA_PATH,
    MODELS_DIR,
    OPTUNA_RESULTS_PATH,
    PREPROCESSOR_PATH,
    get_initial_protocol_summary,
)
from engine.etl import load_corpus_dataframe, run_etl_pipeline
from engine.models_pipeline import (
    predict_single_risk,
    run_cross_validation_and_export_h5,
    run_full_pipeline,
    run_optuna_optimization,
)

app = Flask(__name__)
CORS(app)

_bootstrap_lock = threading.Lock()
_bootstrap_started = False
_bootstrap_status: Dict[str, Any] = {
    "state": "idle",
    "message": "Esperando verificación inicial de artefactos.",
    "error": None,
    "started_at": None,
    "finished_at": None,
}
_pipeline_lock = threading.Lock()
_jobs_lock = threading.Lock()
_jobs: Dict[str, Dict[str, Any]] = {}


def _set_bootstrap_status(**fields: Any) -> None:
    with _bootstrap_lock:
        _bootstrap_status.update(fields)


def _get_bootstrap_status() -> Dict[str, Any]:
    with _bootstrap_lock:
        return dict(_bootstrap_status)


def _start_background_bootstrap():
    """
    Al arrancar el contenedor, verifica si faltan artefactos o si el volumen compartido
    contiene resultados antiguos sin la suite de 4 pruebas estadísticas e interpretaciones.
    Si es necesario, ejecuta de forma segura (bajo _pipeline_lock) la actualización rápida (~15s).
    Se desactiva con SKIP_AUTO_BOOTSTRAP=true o AUTO_BOOTSTRAP_H5=false.
    """
    global _bootstrap_started
    with _bootstrap_lock:
        if _bootstrap_started:
            return
        _bootstrap_started = True
        if os.environ.get("SKIP_AUTO_BOOTSTRAP") == "true":
            _bootstrap_status.update({
                "state": "skipped",
                "message": "Bootstrap automático deshabilitado (SKIP_AUTO_BOOTSTRAP=true).",
                "error": None,
            })
            return
        if os.environ.get("AUTO_BOOTSTRAP_H5", "true").lower() != "true":
            _bootstrap_status.update({
                "state": "skipped",
                "message": "Bootstrap automático deshabilitado (AUTO_BOOTSTRAP_H5=false).",
                "error": None,
            })
            return

        from bootstrap import artifacts_are_up_to_date, ensure_initial_h5_model
        if artifacts_are_up_to_date():
            _bootstrap_status.update({
                "state": "up_to_date",
                "message": "Artefactos e interpretaciones actualizados en volumen compartido.",
                "error": None,
                "finished_at": datetime.now(timezone.utc).isoformat(),
            })
            return

        _bootstrap_status.update({
            "state": "running",
            "message": "Ejecutando bootstrap automático (ETL -> Optuna -> CV + 4 Pruebas -> .h5)...",
            "error": None,
            "started_at": datetime.now(timezone.utc).isoformat(),
            "finished_at": None,
        })

        def _worker():
            try:
                with _pipeline_lock:
                    ensure_initial_h5_model()
                if artifacts_are_up_to_date():
                    _set_bootstrap_status(
                        state="completed",
                        message="Bootstrap completado: modelo .h5 e interpretaciones listos.",
                        error=None,
                        finished_at=datetime.now(timezone.utc).isoformat(),
                    )
                else:
                    _set_bootstrap_status(
                        state="failed",
                        message="Bootstrap finalizó pero faltan artefactos o el gate estadístico bloqueó la exportación.",
                        error="Los artefactos requeridos no quedaron completos tras ensure_initial_h5_model().",
                        finished_at=datetime.now(timezone.utc).isoformat(),
                    )
            except Exception as exc:
                app.logger.exception(f"Error en bootstrap automático .h5: {exc}")
                _set_bootstrap_status(
                    state="failed",
                    message=f"Error en bootstrap automático: {exc}",
                    error=str(exc),
                    finished_at=datetime.now(timezone.utc).isoformat(),
                )

        threading.Thread(target=_worker, daemon=True, name="riskia-h5-bootstrap").start()


_start_background_bootstrap()


def _read_json_if_exists(path: str):
    if os.path.exists(path):
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    return None


def _update_job(job_id: str, **fields: Any) -> None:
    with _jobs_lock:
        if job_id in _jobs:
            _jobs[job_id].update(fields)


def _execute_task(task: str, params: Dict[str, Any], progress_cb=None) -> Dict[str, Any]:
    if task == "etl":
        include_db = bool(params.get("include_db", False))
        seed = int(params.get("seed", 42))
        return run_etl_pipeline(include_db=include_db, seed=seed)

    if task == "optimize":
        n_trials = max(3, min(100, int(params.get("n_trials", 20))))
        max_epochs_per_trial = max(10, min(100, int(params.get("max_epochs_per_trial", 35))))
        df = load_corpus_dataframe()
        return run_optuna_optimization(
            df=df,
            n_trials=n_trials,
            max_epochs_per_trial=max_epochs_per_trial,
            progress_cb=progress_cb,
        )

    if task == "train":
        n_splits = int(params.get("n_splits", 5))
        n_repeats = int(params.get("n_repeats", 3))
        max_epochs = int(params.get("max_epochs", 80))
        best_params = params.get("best_params")
        require_gate = bool(params.get("require_statistical_gate", True))
        force_export = bool(params.get("force_export", False))
        df = load_corpus_dataframe()
        return run_cross_validation_and_export_h5(
            df=df,
            best_params=best_params,
            n_splits=n_splits,
            n_repeats=n_repeats,
            max_epochs=max_epochs,
            require_statistical_gate=require_gate,
            force_export=force_export,
            progress_cb=progress_cb,
        )

    if task == "full_pipeline":
        include_db = bool(params.get("include_db", False))
        n_trials = max(3, min(100, int(params.get("n_trials", 15))))
        n_splits = int(params.get("n_splits", 5))
        n_repeats = int(params.get("n_repeats", 3))
        max_epochs = int(params.get("max_epochs", 80))
        max_epochs_per_trial = max(10, min(100, int(params.get("max_epochs_per_trial", 35))))
        require_gate = bool(params.get("require_statistical_gate", True))
        force_export = bool(params.get("force_export", False))
        return run_full_pipeline(
            include_db=include_db,
            n_trials=n_trials,
            n_splits=n_splits,
            n_repeats=n_repeats,
            max_epochs=max_epochs,
            max_epochs_per_trial=max_epochs_per_trial,
            require_statistical_gate=require_gate,
            force_export=force_export,
            progress_cb=progress_cb,
        )

    raise ValueError(f"Tarea desconocida: {task}")


@app.route("/health", methods=["GET"])
def health():
    h5_exists = os.path.exists(H5_MODEL_PATH)
    return jsonify({
        "status": "healthy",
        "service": "RiskIA-Motor-Flask",
        "h5_model_ready": h5_exists,
        "h5_path": H5_MODEL_PATH,
        "pipeline_busy": _pipeline_lock.locked(),
        "bootstrap_status": _get_bootstrap_status(),
    }), 200


@app.route("/api/motor/protocol", methods=["GET"])
def get_protocol():
    """Devuelve los parámetros iniciales de las Tablas 1, 2 y 3 de RESULTADOS_PROMPTS."""
    return jsonify(get_initial_protocol_summary()), 200


@app.route("/api/motor/status", methods=["GET"])
def motor_status():
    """Estado integral del motor: ETL, Optuna, Validación Cruzada, Pruebas Estadísticas y .h5."""
    h5_exists = os.path.exists(H5_MODEL_PATH)
    prep_exists = os.path.exists(PREPROCESSOR_PATH)
    metadata = _read_json_if_exists(METADATA_PATH)
    etl_summary = _read_json_if_exists(ETL_SUMMARY_PATH)
    optuna_res = _read_json_if_exists(OPTUNA_RESULTS_PATH)
    cv_res = _read_json_if_exists(CV_RESULTS_PATH)

    return jsonify({
        "service": "RiskIA-Motor-Flask",
        "models_dir": MODELS_DIR,
        "pipeline_busy": _pipeline_lock.locked(),
        "bootstrap_status": _get_bootstrap_status(),
        "h5_ready": h5_exists and prep_exists,
        "h5_path": H5_MODEL_PATH,
        "etl_summary": etl_summary,
        "optuna_summary": {
            "best_cv_kappa_w": optuna_res.get("best_cv_kappa_w"),
            "best_params": optuna_res.get("best_params"),
            "n_trials_completed": optuna_res.get("n_trials_completed"),
            "n_trials_pruned": optuna_res.get("n_trials_pruned"),
            "duration_seconds": optuna_res.get("duration_seconds"),
        } if optuna_res else None,
        "cv_summary": {
            "status": cv_res.get("status"),
            "schema_version": cv_res.get("schema_version"),
            "h5_exported": cv_res.get("h5_exported"),
            "exported_model_label": cv_res.get("exported_model_label"),
            "exported_model_category": cv_res.get("exported_model_category"),
            "cv_protocol": cv_res.get("cv_protocol"),
            "duration_seconds": cv_res.get("duration_seconds"),
            "live_models": cv_res.get("live_models"),
            "statistical_tests": cv_res.get("statistical_tests"),
            "xai_feature_importance": cv_res.get("xai_feature_importance"),
        } if cv_res else None,
        "model_metadata": metadata,
    }), 200


@app.route("/api/motor/jobs/start", methods=["POST"])
def start_async_job():
    """Inicia ETL, Optuna, Validación+Estadísticas+.h5 o Pipeline Completo en segundo plano con progreso."""
    payload = request.get_json(silent=True) or {}
    task = str(payload.get("task", "")).strip()
    params = payload.get("params") if isinstance(payload.get("params"), dict) else payload

    if task not in {"etl", "optimize", "train", "full_pipeline"}:
        return jsonify({"error": "task debe ser etl | optimize | train | full_pipeline"}), 400

    job_id = str(uuid.uuid4())[:12]
    created_at = datetime.now(timezone.utc).isoformat()
    with _jobs_lock:
        _jobs[job_id] = {
            "job_id": job_id,
            "task": task,
            "status": "QUEUED",
            "progress": 0,
            "message": "En cola de ejecución...",
            "created_at": created_at,
            "duration_seconds": 0.0,
            "result": None,
            "error": None,
        }

    def _runner():
        t0 = time.perf_counter()
        with _pipeline_lock:
            _update_job(job_id, status="RUNNING", progress=1, message=f"Iniciando {task}...")
            try:
                def _cb(pct: int, msg: str):
                    _update_job(
                        job_id,
                        progress=pct,
                        message=msg,
                        duration_seconds=round(time.perf_counter() - t0, 2),
                    )

                res = _execute_task(task, params, progress_cb=_cb)
                _update_job(
                    job_id,
                    status="COMPLETED",
                    progress=100,
                    message="Completado exitosamente.",
                    duration_seconds=round(time.perf_counter() - t0, 2),
                    result=res,
                )
            except Exception as exc:
                app.logger.exception(f"Error en job {job_id} ({task}): {exc}")
                _update_job(
                    job_id,
                    status="FAILED",
                    message=f"Error: {str(exc)}",
                    duration_seconds=round(time.perf_counter() - t0, 2),
                    error=str(exc),
                )

    threading.Thread(target=_runner, daemon=True, name=f"motor-job-{job_id}").start()
    return jsonify({"job_id": job_id, "task": task, "status": "QUEUED"}), 202


@app.route("/api/motor/jobs/<job_id>", methods=["GET"])
def get_async_job(job_id: str):
    with _jobs_lock:
        job = _jobs.get(job_id)
        if not job:
            return jsonify({"error": "Job no encontrado"}), 404
        return jsonify(dict(job)), 200


@app.route("/api/motor/etl", methods=["POST"])
def trigger_etl():
    payload = request.get_json(silent=True) or {}
    summary = _execute_task("etl", payload)
    return jsonify(summary), 200


@app.route("/api/motor/corpus", methods=["GET"])
def get_corpus():
    limit = int(request.args.get("limit", 120))
    df = load_corpus_dataframe()
    return jsonify({
        "total": len(df),
        "records": df.head(limit).to_dict(orient="records"),
    }), 200


@app.route("/api/motor/optimize", methods=["POST"])
def trigger_optuna():
    payload = request.get_json(silent=True) or {}
    with _pipeline_lock:
        res = _execute_task("optimize", payload)
    return jsonify(res), 200


@app.route("/api/motor/train", methods=["POST"])
def trigger_train_and_export():
    payload = request.get_json(silent=True) or {}
    with _pipeline_lock:
        res = _execute_task("train", payload)
    return jsonify(res), 200


@app.route("/api/motor/run-full-pipeline", methods=["POST"])
def trigger_full_pipeline():
    payload = request.get_json(silent=True) or {}
    with _pipeline_lock:
        res = _execute_task("full_pipeline", payload)
    return jsonify(res), 200


@app.route("/api/motor/predict", methods=["POST"])
def predict():
    payload = request.get_json(silent=True)
    if not payload:
        return jsonify({"error": "Se requiere cuerpo JSON con datos del escenario de riesgo."}), 400
    try:
        result = predict_single_risk(payload)
        return jsonify(result), 200
    except FileNotFoundError as exc:
        return jsonify({"error": str(exc)}), 404
    except Exception as exc:
        return jsonify({"error": f"Error en inferencia .h5: {str(exc)}"}), 500


@app.route("/api/motor/model/metadata", methods=["GET"])
def get_model_metadata():
    meta = _read_json_if_exists(METADATA_PATH)
    if not meta:
        return jsonify({"error": "Metadatos del modelo .h5 aún no disponibles."}), 404
    return jsonify(meta), 200


@app.route("/api/motor/model/download", methods=["GET"])
def download_h5():
    if not os.path.exists(H5_MODEL_PATH):
        return jsonify({"error": "Archivo riskia_model.h5 no encontrado."}), 404
    return send_file(
        H5_MODEL_PATH,
        as_attachment=True,
        download_name="riskia_model.h5",
        mimetype="application/x-hdf5",
    )


if __name__ == "__main__":
    port = int(os.environ.get("FLASK_PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=False)
