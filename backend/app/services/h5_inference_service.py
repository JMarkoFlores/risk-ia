"""Servicio de inferencia directa sobre el modelo HDF5 (.h5) exportado por el Motor Flask + Streamlit."""
import json
import logging
import os
import re
from typing import Any, Dict, List, Optional

import httpx
import numpy as np

from app.config import settings
from app.models.risk import Risk
from app.schemas.assessment import AIAssessmentOutput

logger = logging.getLogger(__name__)

ASSET_CLASS_MAP = {
    "público": 1,
    "publico": 1,
    "uso interno": 2,
    "interno": 2,
    "confidencial": 3,
    "crítica/restringida": 4,
    "critica/restringida": 4,
    "restringida": 4,
    "crítica": 4,
}

VULN_SEV_MAP = {
    "baja": 1,
    "media": 2,
    "alta": 3,
    "crítica": 4,
    "critica": 4,
}

THREAT_SOURCE_MAP = {
    "ambiental": 1,
    "interna": 2,
    "externa": 3,
    "mixta": 3,
}

CONTROL_KEYWORDS = [
    "waf", "edr", "mfa", "cifrado", "siem", "firewall", "backup", "inmutable",
    "segmentación", "segmentacion", "vlan", "rbac", "ids", "ips", "dlp", "zero trust",
    "parche", "autenticación", "autenticacion", "auditoría", "auditoria", "tls", "vpn",
]

EXPOSURE_KEYWORDS = [
    "internet", "público", "publico", "expuesto", "api", "portal", "web",
    "externo", "remoto", "cloud", "vpn", "perimetral", "pasarela",
]

REGULATED_KEYWORDS = [
    "pii", "pci", "gdpr", "financ", "pago", "tarjeta", "salud", "historia clínica",
    "clientes", "nómina", "nomina", "confidencial", "restringid", "transaccional", "credencial",
]


class _H5BundleCache:
    model: Any = None
    preprocessor: Optional[Dict[str, Any]] = None
    metadata: Optional[Dict[str, Any]] = None
    loaded_mtime: float = 0.0
    loaded_meta_mtime: float = 0.0
    last_error: Optional[str] = None


_cache = _H5BundleCache()


def _estimate_controls_coverage(controls_text: str) -> float:
    if not controls_text:
        return 0.0
    low = controls_text.lower()
    if "ninguno" in low or "sin control" in low or "ausencia" in low:
        return 0.05
    hits = sum(1 for kw in CONTROL_KEYWORDS if kw in low)
    return float(min(1.0, round(0.15 + 0.18 * hits, 3)))


def _detect_keyword_flag(text: str, keywords: List[str]) -> int:
    low = (text or "").lower()
    return 1 if any(kw in low for kw in keywords) else 0


def _transform_risk_to_features(risk: Risk, prep: Dict[str, Any]) -> np.ndarray:
    """Transforma una instancia Risk al vector exacto de entrada del modelo .h5 (anti-data-leakage)."""
    asset = risk.asset
    vuln = risk.vulnerability
    threat = risk.threat

    c = int(np.clip(asset.confidentiality if asset else 3, 1, 5))
    i = int(np.clip(asset.integrity if asset else 3, 1, 5))
    a = int(np.clip(asset.availability if asset else 3, 1, 5))
    cia_mean = (c + i + a) / 3.0
    cia_max = float(max(c, i, a))

    ac_raw = (asset.classification if asset else "Uso Interno").lower().strip()
    asset_class_num = ASSET_CLASS_MAP.get(ac_raw, 2)

    vs_raw = (vuln.severity_level if vuln else "Media").lower().strip()
    vuln_sev_num = VULN_SEV_MAP.get(vs_raw, 2)

    ts_raw = (threat.source_type if threat else "Externa").lower().strip()
    threat_source_num = THREAT_SOURCE_MAP.get(ts_raw, 3)

    controls_txt = risk.existing_controls or ""
    controls_cov = _estimate_controls_coverage(controls_txt)

    full_text = " ".join([
        asset.name if asset else "",
        threat.name if threat else "",
        vuln.name if vuln else "",
        risk.scenario or "",
        risk.consequences or "",
        controls_txt,
    ])

    net_exp = _detect_keyword_flag(full_text, EXPOSURE_KEYWORDS)
    reg_flag = _detect_keyword_flag(full_text + " " + ac_raw, REGULATED_KEYWORDS)
    downtime_h = max(0.5, (a ** 2) * (1.2 if net_exp else 0.6))
    downtime_log = float(np.log1p(downtime_h))

    num_vec = np.array([[
        c, i, a, cia_mean, cia_max,
        asset_class_num, vuln_sev_num, threat_source_num,
        controls_cov, net_exp, reg_flag, downtime_log,
    ]], dtype=np.float32)

    # TF-IDF manual idéntico al preprocesador del motor
    vocab = prep["vocabulary"]
    idf = np.array(prep["idf"], dtype=np.float32)
    svd_comp = np.array(prep["svd_components"], dtype=np.float32)
    n_text_comp = int(prep["n_text_components"])

    mat = np.zeros((1, len(idf)), dtype=np.float32)
    unigrams = re.findall(r"(?u)\b\w\w+\b", re.sub(r"\s+", " ", full_text.lower()).strip())
    bigrams = [f"{unigrams[idx]} {unigrams[idx + 1]}" for idx in range(len(unigrams) - 1)]
    counts: Dict[int, int] = {}
    for tok in unigrams + bigrams:
        if tok in vocab:
            col = vocab[tok]
            counts[col] = counts.get(col, 0) + 1
    for col, tf_val in counts.items():
        mat[0, col] = (1.0 + np.log(float(tf_val))) * idf[col]
    norm = np.linalg.norm(mat[0])
    if norm > 0:
        mat[0] /= norm

    text_emb = mat @ svd_comp.T
    if text_emb.shape[1] < n_text_comp:
        pad = np.zeros((1, n_text_comp - text_emb.shape[1]), dtype=np.float32)
        text_emb = np.hstack([text_emb, pad])

    X_raw = np.hstack([num_vec, text_emb.astype(np.float32)])
    mean = np.array(prep["scaler_mean"], dtype=np.float32)
    scale = np.array(prep["scaler_scale"], dtype=np.float32)
    return ((X_raw - mean) / scale).astype(np.float32)


def _compute_symbolic_rule_priors_for_risk(risk: Risk) -> np.ndarray:
    """
    Motor simbólico ISO/IEC 27005 equivalente al de motor/engine/models_pipeline.py
    para alimentar la rama de reglas del Modelo Híbrido Neuro-Simbólico (.h5).
    """
    asset = risk.asset
    vuln = risk.vulnerability
    threat = risk.threat

    c_v = int(np.clip(asset.confidentiality if asset else 3, 1, 5))
    i_v = int(np.clip(asset.integrity if asset else 3, 1, 5))
    a_v = int(np.clip(asset.availability if asset else 3, 1, 5))

    v_sev = (vuln.severity_level if vuln else "Media").lower()
    v_name = (vuln.name if vuln else "").lower()
    t_src = (threat.source_type if threat else "Externa").lower()
    t_name = (threat.name if threat else "").lower()
    ctrls = (risk.existing_controls or "").lower()
    a_cls = (asset.classification if asset else "Uso Interno").lower()
    txt = f"{v_name} {t_name} {(risk.scenario or '').lower()} {(risk.consequences or '').lower()}"

    ctrl_keywords = ("waf", "mfa", "edr", "siem", "firewall", "vlan", "tls", "cifrado", "parche", "rbac", "backup", "cdn")
    exposure_keywords = ("internet", "expuest", "api", "gateway", "pasarela", "públic", "public", "remoto")
    regulated_keywords = ("pii", "pci", "gdpr", "financ", "tarjeta", "clientes", "regulad", "secreto")

    p_score = 3.0
    if "crít" in v_sev or "crit" in v_sev:
        p_score += 1.4
    elif "alta" in v_sev:
        p_score += 0.8
    elif "baja" in v_sev:
        p_score -= 1.2

    if "extern" in t_src:
        p_score += 0.35
    elif "ambient" in t_src:
        p_score -= 0.55

    if any(k in txt for k in ("rce", "inyección", "inyec", "ransomware", "defecto", "sql")):
        p_score += 0.4
    if any(k in txt for k in exposure_keywords):
        p_score += 0.25

    if "ninguno" in ctrls or "sin control" in ctrls or "sin waf" in ctrls or "ausencia" in ctrls:
        p_score += 0.55
    else:
        hits = sum(1 for kw in ctrl_keywords if kw in ctrls)
        p_score -= min(1.05, 0.30 * hits)
    p_score = float(np.clip(p_score, 1.0, 5.0))

    cia_mean = (c_v + i_v + a_v) / 3.0
    cia_max = float(max(c_v, i_v, a_v))
    i_score = 0.55 * cia_max + 0.45 * cia_mean
    if "crít" in a_cls or "crit" in a_cls or "restring" in a_cls:
        i_score += 0.35
    elif "confid" in a_cls:
        i_score += 0.10
    elif "públic" in a_cls or "public" in a_cls:
        i_score -= 0.40
    if any(k in txt for k in regulated_keywords):
        i_score += 0.20
    i_score = float(np.clip(i_score, 1.0, 5.0))

    bins = np.array([1.0, 2.0, 3.0, 4.0, 5.0], dtype=np.float32)
    sigma2 = 2.0 * (0.75 ** 2)
    p_logits = -((bins - p_score) ** 2) / sigma2
    p_probs = np.exp(p_logits - np.max(p_logits))
    p_probs /= np.sum(p_probs)

    i_logits = -((bins - i_score) ** 2) / sigma2
    i_probs = np.exp(i_logits - np.max(i_logits))
    i_probs /= np.sum(i_probs)

    priors = np.zeros((1, 10), dtype=np.float32)
    priors[0, :5] = p_probs.astype(np.float32)
    priors[0, 5:] = i_probs.astype(np.float32)
    return priors


def get_loaded_h5_model_label() -> str:
    meta = _cache.metadata or {}
    return str(meta.get("model_label") or meta.get("model_name") or "RiskIA (.h5)")


def _read_json_safe(path: str) -> tuple[Optional[Dict[str, Any]], Optional[str]]:
    if not os.path.exists(path):
        return None, None
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f), None
    except Exception as exc:
        return None, f"Error leyendo {os.path.basename(path)}: {exc}"


def load_h5_model(force_reload: bool = False) -> bool:
    """Carga el modelo .h5 y preprocesador desde el volumen compartido /app/models."""
    h5_path = settings.H5_MODEL_PATH
    prep_path = settings.H5_PREPROCESSOR_PATH
    meta_path = settings.H5_METADATA_PATH

    meta_mtime = os.path.getmtime(meta_path) if os.path.exists(meta_path) else 0.0

    if not os.path.exists(h5_path) or not os.path.exists(prep_path):
        _cache.model = None
        _cache.preprocessor = None
        meta, meta_err = _read_json_safe(meta_path)
        _cache.metadata = meta
        _cache.loaded_meta_mtime = meta_mtime
        missing_files = [
            os.path.basename(p) for p in (h5_path, prep_path) if not os.path.exists(p)
        ]
        _cache.last_error = (
            f"Artefactos pendientes en {settings.MODELS_DIR}: falta {', '.join(missing_files)}."
            + (f" ({meta_err})" if meta_err else "")
        )
        return False

    mtime = os.path.getmtime(h5_path)
    if (
        not force_reload
        and _cache.model is not None
        and _cache.loaded_mtime == mtime
        and _cache.loaded_meta_mtime == meta_mtime
    ):
        return True

    try:
        os.environ.setdefault("TF_CPP_MIN_LOG_LEVEL", "2")
        import tensorflow as tf

        model = tf.keras.models.load_model(h5_path, compile=False)
        with open(prep_path, "r", encoding="utf-8") as f:
            prep = json.load(f)
        meta, meta_err = _read_json_safe(meta_path)

        _cache.model = model
        _cache.preprocessor = prep
        _cache.metadata = meta
        _cache.loaded_mtime = mtime
        _cache.loaded_meta_mtime = meta_mtime
        _cache.last_error = meta_err
        logger.info(f"Modelo .h5 cargado exitosamente desde {h5_path}")
        return True
    except Exception as exc:
        _cache.model = None
        _cache.last_error = str(exc)
        logger.warning(f"No se pudo cargar el modelo .h5: {exc}")
        return False


async def get_h5_model_status() -> Dict[str, Any]:
    """Verifica el estado del modelo .h5 local y la conectividad con el Motor Flask."""
    loaded = load_h5_model(force_reload=False)
    motor_connected = False
    motor_status_data = None
    motor_full_status = None
    motor_error: Optional[str] = None
    if settings.MOTOR_API_URL:
        try:
            async with httpx.AsyncClient(timeout=3.0) as client:
                r = await client.get(f"{settings.MOTOR_API_URL}/health")
                if r.status_code == 200:
                    motor_connected = True
                    motor_status_data = r.json()
                else:
                    motor_error = f"Motor Flask /health respondió HTTP {r.status_code}"

                # Consultar /api/motor/status si falta metadata o bootstrap sigue corriendo/falló
                bs_state = (motor_status_data or {}).get("bootstrap_status", {}).get("state")
                if not loaded or not _cache.metadata or bs_state in {"running", "failed"}:
                    r_full = await client.get(f"{settings.MOTOR_API_URL}/api/motor/status")
                    if r_full.status_code == 200:
                        motor_full_status = r_full.json()
        except Exception as exc:
            motor_connected = False
            motor_error = f"No se pudo conectar con Motor Flask ({settings.MOTOR_API_URL}): {exc}"

    cv_path = os.path.join(settings.MODELS_DIR, "cv_verification_results.json")
    cv_disk, cv_err = _read_json_safe(cv_path)

    meta = _cache.metadata or (motor_full_status or {}).get("model_metadata") or {}
    cv_summary = cv_disk or (motor_full_status or {}).get("cv_summary") or {}
    stat_validation = meta.get("statistical_validation") or cv_summary.get("statistical_tests")

    bootstrap_status = (
        (motor_status_data or {}).get("bootstrap_status")
        or (motor_full_status or {}).get("bootstrap_status")
    )
    last_error = _cache.last_error or cv_err

    return {
        "h5_loaded": loaded,
        "h5_exists": os.path.exists(settings.H5_MODEL_PATH),
        "h5_path": settings.H5_MODEL_PATH,
        "models_dir": settings.MODELS_DIR,
        "model_version": meta.get("model_version"),
        "model_label": meta.get("model_label"),
        "model_category": meta.get("model_category"),
        "h5_sha256": meta.get("h5_sha256"),
        "h5_size_kb": meta.get("h5_size_kb"),
        "framework": meta.get("framework"),
        "cv_status": cv_summary.get("status"),
        "cv_protocol": cv_summary.get("cv_protocol"),
        "live_models": cv_summary.get("live_models"),
        "cv_metrics": meta.get("cv_metrics"),
        "statistical_validation": stat_validation,
        "hyperparameters": meta.get("hyperparameters"),
        "xai_top_features": meta.get("xai_top_features"),
        "exported_at": meta.get("exported_at"),
        "motor_api_url": settings.MOTOR_API_URL,
        "motor_connected": motor_connected,
        "motor_health": motor_status_data,
        "motor_error": motor_error,
        "bootstrap_status": bootstrap_status,
        "last_error": last_error,
    }


def evaluate_risk_with_h5_model(risk: Risk) -> Optional[AIAssessmentOutput]:
    """Ejecuta inferencia directa con el modelo Keras .h5 y construye salida estructurada ISO 27005."""
    if not load_h5_model(force_reload=False):
        return None
    if _cache.model is None or _cache.preprocessor is None:
        return None

    X = _transform_risk_to_features(risk, _cache.preprocessor)
    if len(getattr(_cache.model, "inputs", [])) == 2:
        R = _compute_symbolic_rule_priors_for_risk(risk)
        p_probs, i_probs = _cache.model([X, R], training=False)
    else:
        p_probs, i_probs = _cache.model(X, training=False)
    p_probs = p_probs.numpy()[0]
    i_probs = i_probs.numpy()[0]

    est_p = int(np.argmax(p_probs) + 1)
    est_i = int(np.argmax(i_probs) + 1)
    confidence = float(np.clip((np.max(p_probs) + np.max(i_probs)) / 2.0, 0.0, 1.0))

    score = est_p * est_i
    scenario_lower = ((risk.scenario or "") + " " + (risk.consequences or "")).lower()
    if score >= 17:
        suggested_treatment = "Mitigar"
        rec_controls = [
            "ISO/IEC 27001:2022 A.8.8 Gestión de vulnerabilidades técnicas",
            "ISO/IEC 27001:2022 A.8.20 Seguridad de redes",
            "ISO/IEC 27001:2022 A.5.24 Planificación y preparación de respuesta a incidentes",
        ]
    elif score >= 10:
        suggested_treatment = "Mitigar"
        rec_controls = [
            "ISO/IEC 27001:2022 A.8.7 Protección contra malware",
            "ISO/IEC 27001:2022 A.5.15 Control de acceso",
            "ISO/IEC 27001:2022 A.8.12 Prevención de fuga de datos",
        ]
    elif score >= 5:
        suggested_treatment = "Transferir" if "externo" in scenario_lower else "Mitigar"
        rec_controls = [
            "ISO/IEC 27001:2022 A.8.15 Registro y monitoreo de eventos",
            "ISO/IEC 27001:2022 A.6.3 Concientización y capacitación en ciberseguridad",
        ]
    else:
        suggested_treatment = "Aceptar"
        rec_controls = [
            "ISO/IEC 27001:2022 A.5.1 Políticas de seguridad de la información",
            "ISO/IEC 27001:2022 A.8.16 Actividades de monitoreo periódico",
        ]

    meta = _cache.metadata or {}
    xai_top = [f.get("feature") for f in (meta.get("xai_top_features") or [])[:4]]
    asset = risk.asset
    vuln = risk.vulnerability
    threat = risk.threat

    factors = [
        f"Inferencia Neuronal .h5 (versión {meta.get('model_version', 'local')}, confianza={confidence:.2f})",
        f"Tríada CID del activo {asset.name if asset else 'N/A'} (C={asset.confidentiality if asset else 3}, I={asset.integrity if asset else 3}, A={asset.availability if asset else 3})",
        f"Severidad de vulnerabilidad ({vuln.name if vuln else 'N/A'}: {vuln.severity_level if vuln else 'Media'})",
        f"Variables XAI determinantes: {', '.join(xai_top) if xai_top else 'CID, severidad, controles'}",
    ]
    evidences = [
        f"Artefacto HDF5: {os.path.basename(settings.H5_MODEL_PATH)} (SHA256={str(meta.get('h5_sha256', ''))[:10]})",
        f"Activo: {asset.code if asset else 'N/A'} | Amenaza: {threat.code if threat else 'N/A'} | Vulnerabilidad: {vuln.code if vuln else 'N/A'}",
    ]
    justification = (
        f"Evaluación neuro-simbólica mediante modelo Keras .h5 ({meta.get('model_version', 'RiskIA-H5')}): "
        f"se estimó Probabilidad={est_p}/5 (certeza {np.max(p_probs):.2f}) e Impacto={est_i}/5 (certeza {np.max(i_probs):.2f}) "
        f"considerando la clasificación '{asset.classification if asset else 'N/A'}' del activo, severidad '{vuln.severity_level if vuln else 'Media'}' "
        f"y cobertura de controles reportados. El motor backend ejecuta el cálculo determinista P×I={score}/25."
    )

    return AIAssessmentOutput(
        estimated_probability=est_p,
        estimated_impact=est_i,
        confidence_score=round(confidence, 4),
        uncertainty_flag=(confidence < 0.55),
        needs_human_review=True,
        factors_considered=factors,
        evidences_considered=evidences,
        justification=justification,
        suggested_treatment=suggested_treatment,
        recommended_controls=rec_controls,
    )
