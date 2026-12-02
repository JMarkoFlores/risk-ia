"""Asistente conversacional RiskIA con GroqCloud, control de UI (tema/idioma) y acceso en vivo a PostgreSQL."""
import json
import logging
import re
import unicodedata
from typing import Any, Dict, List, Optional, Tuple

import httpx
from sqlalchemy import desc
from sqlalchemy.orm import Session

from app.config import settings
from app.models.asset import Asset
from app.models.assessment import RiskAssessment
from app.models.audit import AuditLog
from app.models.experiment import Experiment
from app.models.risk import Risk
from app.models.threat_vuln import ExistingControl, Threat, Vulnerability
from app.models.treatment import RiskTreatment
from app.models.user import User
from app.services.analytics_service import get_dashboard_kpis
from app.services.h5_inference_service import get_h5_model_status

logger = logging.getLogger(__name__)

GROQ_API_URL = "https://api.groq.com/openai/v1/chat/completions"


def _strip_accents(text: str) -> str:
    return "".join(
        ch for ch in unicodedata.normalize("NFKD", text.lower())
        if not unicodedata.combining(ch)
    )


def detect_ui_commands(
    message: str,
    current_theme: str,
    current_language: str,
) -> Tuple[List[Dict[str, str]], List[str], bool]:
    """
    Detecta intenciones explícitas de cambio de tema (oscuro/claro) o idioma (es/en).
    Retorna: (actions_to_execute, status_notes_for_user, is_pure_ui_command).
    """
    norm = _strip_accents(message).strip()
    actions: List[Dict[str, str]] = []
    notes: List[str] = []

    wants_dark = bool(re.search(
        r"\b(modo oscuro|tema oscuro|oscuro|dark mode|dark theme|night mode|switch to dark|turn on dark)\b",
        norm,
    ))
    wants_light = bool(re.search(
        r"\b(modo claro|tema claro|claro|light mode|light theme|day mode|switch to light|turn on light)\b",
        norm,
    ))
    wants_en = bool(re.search(
        r"\b(ingles|english|en ingles|to english|in english|switch to english|idioma ingles)\b",
        norm,
    ))
    wants_es = bool(re.search(
        r"\b(espanol|spanish|en espanol|to spanish|in spanish|switch to spanish|idioma espanol|castellano)\b",
        norm,
    ))

    # Evitar falso positivo cuando el usuario pregunta qué es el tema o idioma sin pedir cambio
    change_verb = bool(re.search(
        r"\b(cambia|cambiar|cambialo|cambiate|pon|poner|ponlo|pasa|pasar|pasalo|activa|activar|activalo|usa|usar|vuelve|coloca|traduce|traducir|switch|change|set|turn|enable|translate|use|make|go)\b",
        norm,
    ))
    short_command = len(norm.split()) <= 6

    target_lang = "en" if wants_en and not wants_es else ("es" if wants_es and not wants_en else current_language)
    if wants_en and wants_es:
        target_lang = current_language

    if (wants_dark and not wants_light) and (change_verb or short_command):
        if current_theme == "dark":
            notes.append(
                "The application is already in dark mode."
                if target_lang == "en"
                else "El sistema ya está en modo oscuro."
            )
        else:
            actions.append({"type": "set_theme", "value": "dark"})
            notes.append(
                "Switched to dark mode."
                if target_lang == "en"
                else "Listo, cambié el sistema a modo oscuro."
            )
    elif (wants_light and not wants_dark) and (change_verb or short_command):
        if current_theme == "light":
            notes.append(
                "The application is already in light mode."
                if target_lang == "en"
                else "El sistema ya está en modo claro."
            )
        else:
            actions.append({"type": "set_theme", "value": "light"})
            notes.append(
                "Switched to light mode."
                if target_lang == "en"
                else "Listo, cambié el sistema a modo claro."
            )

    if (wants_en and not wants_es) and (change_verb or short_command):
        if current_language == "en":
            notes.append("The interface is already set to English.")
        else:
            actions.append({"type": "set_language", "value": "en"})
            notes.append("Done! I switched the system language to English.")
    elif (wants_es and not wants_en) and (change_verb or short_command):
        if current_language == "es":
            notes.append("La interfaz ya está en español.")
        else:
            actions.append({"type": "set_language", "value": "es"})
            notes.append("¡Listo! Cambié el idioma del sistema a español.")

    # ¿Es un comando puramente de UI sin pregunta de datos/sistema?
    has_question = "?" in message or bool(re.search(
        r"\b(cuantos|cuantas|cual|cuales|que es|como funciona|dime|muestra|lista|explica|resumen|riesgos|activos|base de datos|bd|database|how many|what is|explain|show|list|summary|risks|assets)\b",
        norm,
    ))
    is_pure_ui = bool(notes) and not has_question
    return actions, notes, is_pure_ui


def build_live_system_and_db_context(db: Session, h5_status: Dict[str, Any]) -> str:
    """Construye un resumen actualizado y compacto de PostgreSQL y de la arquitectura RiskIA."""
    kpis = get_dashboard_kpis(db)

    total_assets = db.query(Asset).count()
    assets_list = db.query(Asset).order_by(desc(Asset.created_at)).limit(15).all()

    active_risks = (
        db.query(Risk)
        .filter(Risk.is_deleted == None)
        .order_by(desc(Risk.created_at))
        .limit(25)
        .all()
    )
    risks_summary = []
    for r in active_risks:
        latest_a = (
            db.query(RiskAssessment)
            .filter(RiskAssessment.risk_id == r.id)
            .order_by(desc(RiskAssessment.assessment_cycle))
            .first()
        )
        score = None
        level = None
        val_status = None
        if latest_a:
            val_status = latest_a.validation_status
            if latest_a.human_validation:
                score = latest_a.human_validation.validated_score
                level = latest_a.human_validation.validated_level
            elif latest_a.ai_assessment:
                score = latest_a.ai_assessment.calculated_score
                level = latest_a.ai_assessment.risk_level
        risks_summary.append({
            "code": r.code,
            "name": r.name,
            "department": r.department,
            "status": r.status,
            "asset": r.asset.name if r.asset else "N/A",
            "score": score,
            "level": level,
            "validation_status": val_status,
        })

    treatments = db.query(RiskTreatment).order_by(desc(RiskTreatment.created_at)).limit(15).all()
    treatments_summary = [
        {
            "risk_code": t.risk.code if t.risk else None,
            "strategy": t.strategy,
            "title": t.title,
            "status": t.status,
            "progress_percent": t.progress_percent,
            "residual_score": t.residual_score,
            "residual_level": t.residual_level,
        }
        for t in treatments
    ]

    threats_count = db.query(Threat).filter(Threat.is_active == True).count()
    vulns_count = db.query(Vulnerability).filter(Vulnerability.is_active == True).count()
    controls_count = db.query(ExistingControl).filter(ExistingControl.is_active == True).count()
    users_count = db.query(User).filter(User.is_active == True).count()
    experiments = db.query(Experiment).order_by(desc(Experiment.created_at)).limit(5).all()
    audit_count = db.query(AuditLog).count()
    recent_audits = db.query(AuditLog).order_by(desc(AuditLog.timestamp)).limit(5).all()

    stat_val = h5_status.get("statistical_validation") or {}
    context_obj = {
        "platform": {
            "name": "RiskIA — Plataforma Inteligente de Gestión de Riesgos de Ciberseguridad",
            "standards": ["ISO/IEC 27001:2022", "ISO/IEC 27005:2022", "NIST RMF"],
            "risk_formula": "Deterministic P × I (1..25): Bajo (1-4), Medio (5-9), Alto (10-16), Crítico (17-25)",
            "modules": [
                "1. Dashboard", "2. Activos de Información", "3. Catálogos (Amenazas/Vulnerabilidades/Controles)",
                "4. Registro de Riesgos", "5. Evaluación de Riesgos con IA (.h5 / LLM)",
                "6. Validación Humana (Human-in-the-Loop)", "7. Tratamiento y Control",
                "8. Tablas Analíticas (XAI)", "9. Reportes y Gráficos 600 DPI",
                "10. Investigación Científica", "11. Bitácora de Auditoría", "12. Configuración y Rúbricas",
                "Motor ML/DL (/motor/ — ETL -> Optuna -> CV 5x3 + 4 Pruebas Estadísticas -> .h5)"
            ],
        },
        "kpis": {
            "total_risks": kpis.total_risks,
            "active_critical_risks": kpis.active_critical_risks,
            "risks_pending_validation": kpis.risks_pending_validation,
            "risks_by_criticality": kpis.risks_by_criticality,
            "pending_treatments": kpis.pending_treatments,
            "overdue_treatments": kpis.overdue_treatments,
            "completed_treatment_rate_pct": kpis.completed_treatment_rate,
            "ai_acceptance_rate_pct": kpis.ai_acceptance_rate,
            "avg_validation_duration_seconds": kpis.avg_validation_duration_seconds,
            "avg_residual_reduction_pct": kpis.avg_residual_reduction,
        },
        "counts": {
            "assets": total_assets,
            "threats": threats_count,
            "vulnerabilities": vulns_count,
            "existing_controls": controls_count,
            "active_users": users_count,
            "audit_logs": audit_count,
            "experiments": db.query(Experiment).count(),
        },
        "assets_sample": [
            {
                "code": a.code,
                "name": a.name,
                "category": a.category,
                "classification": a.classification,
                "department": a.department,
                "C": a.confidentiality,
                "I": a.integrity,
                "A": a.availability,
            }
            for a in assets_list
        ],
        "risks": risks_summary,
        "treatments": treatments_summary,
        "experiments_recent": [
            {
                "code": e.code,
                "model_used": e.model_used,
                "sample_count": e.sample_count,
                "weighted_kappa": e.weighted_kappa,
                "concordance_rate": e.concordance_rate,
            }
            for e in experiments
        ],
        "recent_audits": [
            {
                "module": au.module,
                "action": au.action,
                "result": au.operation_result,
                "timestamp": au.timestamp.isoformat() if au.timestamp else None,
            }
            for au in recent_audits
        ],
        "ml_h5_motor": {
            "h5_loaded": h5_status.get("h5_loaded"),
            "model_version": h5_status.get("model_version"),
            "model_label": h5_status.get("model_label"),
            "model_category": h5_status.get("model_category"),
            "best_overall_model": stat_val.get("best_overall_model"),
            "best_overall_category": stat_val.get("best_overall_category"),
            "most_efficient_model": stat_val.get("most_efficient_model"),
            "cv_metrics": h5_status.get("cv_metrics"),
            "model_ranking": stat_val.get("model_ranking"),
            "export_gate": stat_val.get("export_gate"),
        },
    }
    return json.dumps(context_obj, ensure_ascii=False, default=str)


def _extract_llm_actions(
    reply_text: str,
    current_theme: str,
    current_language: str,
    existing_actions: List[Dict[str, str]],
) -> Tuple[str, List[Dict[str, str]]]:
    """Extrae etiquetas opcionales [[ACTION:key=value]] devueltas por el LLM."""
    actions = list(existing_actions)
    seen = {(a["type"], a["value"]) for a in actions}

    for match in re.finditer(r"\[\[ACTION:(set_theme|set_language)=([a-zA-Z]+)\]\]", reply_text):
        act_type, act_val = match.group(1), match.group(2).lower()
        if act_type == "set_theme" and act_val in {"dark", "light"} and act_val != current_theme:
            if (act_type, act_val) not in seen:
                actions.append({"type": act_type, "value": act_val})
                seen.add((act_type, act_val))
        elif act_type == "set_language" and act_val in {"es", "en"} and act_val != current_language:
            if (act_type, act_val) not in seen:
                actions.append({"type": act_type, "value": act_val})
                seen.add((act_type, act_val))

    cleaned = re.sub(r"\s*\[\[ACTION:[^\]]+\]\]\s*", " ", reply_text).strip()
    return cleaned, actions


async def process_chat_message(
    db: Session,
    message: str,
    history: Optional[List[Dict[str, str]]] = None,
    current_theme: str = "dark",
    current_language: str = "es",
    username: str = "usuario",
) -> Dict[str, Any]:
    """
    Procesa un mensaje de texto o transcripción de voz:
    - Detecta y valida comandos de UI (modo oscuro/claro, idioma es/en) verificando estado actual.
    - Consulta datos en tiempo real de PostgreSQL + estado del Motor ML/DL .h5.
    - Invoca GroqCloud (Llama 3.3 70B) si GROQ_API_KEY está configurado.
    """
    clean_msg = (message or "").strip()
    if not clean_msg:
        return {
            "reply": "Por favor escribe o dicta una consulta." if current_language == "es" else "Please type or speak a question.",
            "actions": [],
            "provider": "system",
            "model": "validator",
            "groq_configured": bool(settings.GROQ_API_KEY and len(settings.GROQ_API_KEY.strip()) > 10),
        }

    actions, ui_notes, is_pure_ui = detect_ui_commands(clean_msg, current_theme, current_language)
    effective_lang = next(
        (a["value"] for a in actions if a["type"] == "set_language"),
        current_language,
    )
    effective_theme = next(
        (a["value"] for a in actions if a["type"] == "set_theme"),
        current_theme,
    )

    groq_key = (settings.GROQ_API_KEY or "").strip()
    groq_configured = len(groq_key) > 10

    if is_pure_ui:
        return {
            "reply": " ".join(ui_notes),
            "actions": actions,
            "provider": "ui_controller",
            "model": "intent-detector",
            "groq_configured": groq_configured,
        }

    h5_status = await get_h5_model_status()
    db_context_json = build_live_system_and_db_context(db, h5_status)

    if not groq_configured:
        # Fallback útil cuando aún no se ha configurado GROQ_API_KEY
        ctx = json.loads(db_context_json)
        kpis = ctx["kpis"]
        prefix = (" ".join(ui_notes) + "\n\n") if ui_notes else ""
        if effective_lang == "en":
            fallback = (
                f"{prefix}GroqCloud API key (`GROQ_API_KEY`) is not configured yet in `.env` / Dokploy. "
                f"However, here is a live PostgreSQL snapshot: **{kpis['total_risks']}** total risks "
                f"(**{kpis['active_critical_risks']}** active critical, **{kpis['risks_pending_validation']}** pending validation), "
                f"**{ctx['counts']['assets']}** assets, and `.h5` model loaded: **{ctx['ml_h5_motor']['h5_loaded']}** "
                f"(version `{ctx['ml_h5_motor']['model_version']}`)."
            )
        else:
            fallback = (
                f"{prefix}Aún no está configurada la clave `GROQ_API_KEY` de GroqCloud en `.env` o Dokploy. "
                f"De todas formas, según PostgreSQL en vivo tienes **{kpis['total_risks']}** riesgos "
                f"(**{kpis['active_critical_risks']}** críticos activos, **{kpis['risks_pending_validation']}** pendientes de validación), "
                f"**{ctx['counts']['assets']}** activos registrados y modelo `.h5` cargado: **{ctx['ml_h5_motor']['h5_loaded']}** "
                f"(versión `{ctx['ml_h5_motor']['model_version']}`)."
            )
        return {
            "reply": fallback,
            "actions": actions,
            "provider": "local_db_fallback",
            "model": "fallback",
            "groq_configured": False,
        }

    system_prompt = (
        "Eres el Asistente Inteligente oficial de **RiskIA** (Plataforma de Gestión de Riesgos de Ciberseguridad "
        "basada en ISO/IEC 27001:2022, ISO/IEC 27005:2022 y NIST RMF).\n"
        f"Usuario conectado: {username}.\n"
        f"Estado ACTUAL de la interfaz antes de esta respuesta: tema={current_theme} (dark/light), idioma={current_language} (es/en).\n"
        f"Acciones de interfaz ya ejecutadas por tu controlador en este turno: {json.dumps(ui_notes, ensure_ascii=False)}.\n"
        "REGLAS IMPORTANTES:\n"
        f"1. Responde en {'inglés' if effective_lang == 'en' else 'español'} de forma clara, precisa y concisa (ideal tanto para leer como para escuchar por voz).\n"
        "2. Si el usuario pidió cambiar el tema (oscuro/claro) o el idioma (español/inglés) y ya estaba en ese estado, indícalo claramente "
        "(ej. 'El sistema ya está en modo oscuro'). Si es un pedido indirecto que el controlador no detectó y realmente debes cambiarlo, "
        "incluye al final [[ACTION:set_theme=dark]], [[ACTION:set_theme=light]], [[ACTION:set_language=en]] o [[ACTION:set_language=es]] "
        "SOLO si el estado actual es diferente.\n"
        "3. Para preguntas sobre datos de la base de datos o estado del modelo .h5, usa EXCLUSIVAMENTE los datos reales del JSON siguiente; "
        "no inventes cifras, códigos ni registros.\n"
        "4. Si te preguntan cómo funciona el sistema, explica los módulos reales de RiskIA (flujo ISO 27005, matriz determinista P×I, "
        "validación humana HITL, tratamientos, reportes 600 DPI y Motor ML/DL .h5).\n\n"
        f"DATOS EN VIVO DE POSTGRESQL Y MOTOR .H5:\n{db_context_json}"
    )

    messages: List[Dict[str, str]] = [{"role": "system", "content": system_prompt}]
    for item in (history or [])[-8:]:
        role = item.get("role")
        content = (item.get("content") or "").strip()
        if role in {"user", "assistant"} and content:
            messages.append({"role": role, "content": content})
    messages.append({"role": "user", "content": clean_msg})

    try:
        candidate_models = []
        for m in [settings.GROQ_MODEL, "openai/gpt-oss-120b", "openai/gpt-oss-20b", "qwen/qwen3.8-27b"]:
            if m and m not in candidate_models:
                candidate_models.append(m)

        async with httpx.AsyncClient(timeout=30.0) as client:
            last_exc: Optional[Exception] = None
            data: Optional[Dict[str, Any]] = None
            used_model = candidate_models[0]

            for model_id in candidate_models:
                used_model = model_id
                resp = await client.post(
                    GROQ_API_URL,
                    headers={
                        "Authorization": f"Bearer {groq_key}",
                        "Content-Type": "application/json",
                    },
                    json={
                        "model": model_id,
                        "messages": messages,
                        "temperature": 0.2,
                        "max_tokens": 700,
                    },
                )
                if resp.status_code == 404:
                    last_exc = httpx.HTTPStatusError(
                        f"Modelo {model_id} no disponible (404)",
                        request=resp.request,
                        response=resp,
                    )
                    continue
                resp.raise_for_status()
                data = resp.json()
                break

            if data is None:
                # Intentar descubrir dinámicamente un modelo de texto activo en GroqCloud
                models_resp = await client.get(
                    "https://api.groq.com/openai/v1/models",
                    headers={"Authorization": f"Bearer {groq_key}"},
                )
                if models_resp.status_code == 200:
                    discovered = [
                        m["id"]
                        for m in models_resp.json().get("data", [])
                        if m.get("active")
                        and "text" in (m.get("output_modalities") or ["text"])
                        and "guard" not in m["id"].lower()
                    ]
                    if discovered:
                        used_model = discovered[0]
                        resp = await client.post(
                            GROQ_API_URL,
                            headers={
                                "Authorization": f"Bearer {groq_key}",
                                "Content-Type": "application/json",
                            },
                            json={
                                "model": used_model,
                                "messages": messages,
                                "temperature": 0.2,
                                "max_tokens": 700,
                            },
                        )
                        resp.raise_for_status()
                        data = resp.json()
                if data is None and last_exc is not None:
                    raise last_exc

            raw_reply = (data or {})["choices"][0]["message"]["content"]
            # Limpiar etiquetas de razonamiento <think>...</think> si algún modelo las incluye
            raw_reply = re.sub(r"<think>[\s\S]*?</think>\s*", "", raw_reply).strip()
            cleaned_reply, final_actions = _extract_llm_actions(
                raw_reply, current_theme, current_language, actions
            )
            return {
                "reply": cleaned_reply,
                "actions": final_actions,
                "provider": "groqcloud",
                "model": used_model,
                "groq_configured": True,
            }
    except Exception as exc:
        logger.warning(f"Error consultando GroqCloud: {exc}")
        prefix = (" ".join(ui_notes) + "\n\n") if ui_notes else ""
        err_msg = (
            f"{prefix}No se pudo conectar con GroqCloud en este momento ({exc}). Verifica tu `GROQ_API_KEY`."
            if effective_lang == "es"
            else f"{prefix}Could not reach GroqCloud right now ({exc}). Please check your `GROQ_API_KEY`."
        )
        return {
            "reply": err_msg,
            "actions": actions,
            "provider": "groqcloud_error",
            "model": settings.GROQ_MODEL,
            "groq_configured": True,
        }
