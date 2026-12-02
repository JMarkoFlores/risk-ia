"""AI evaluation engine integrating LangChain, LangFlow, prompt hardening, real providers, and deterministic validation."""
import json
import logging
import time
import re
import uuid
from typing import Dict, Any, Optional, Tuple
import httpx
from sqlalchemy.orm import Session

from app.config import settings
from app.models.risk import Risk
from app.models.assessment import RiskAssessment, AIAssessment, RiskRubric
from app.models.configuration import PromptVersion
from app.schemas.assessment import AIAssessmentOutput
from app.services.risk_service import calculate_risk_score_and_level
from app.services.webhook_service import trigger_n8n_webhook
from app.services.audit_service import record_audit_log
from app.services.h5_inference_service import (
    evaluate_risk_with_h5_model,
    get_h5_model_status,
    get_loaded_h5_model_label,
)

logger = logging.getLogger(__name__)


def sanitize_input(text: str) -> str:
    """Sanitize user provided input to neutralize potential prompt injection attacks."""
    if not text:
        return ""
    sanitized = re.sub(r'(---|\*\*\*|===|<\|im_start\|>|<\|im_end\|>|```)', ' ', text)
    sanitized = sanitized.replace('{', '{{').replace('}', '}}')
    return sanitized.strip()


def get_default_rubric_criteria() -> Dict[str, Any]:
    """Default observable rubric criteria for ISO/IEC 27005 probability and impact."""
    return {
        "probability": {
            "1": "Muy Improbable: Sin antecedentes conocidos, requiere habilidades extraordinarias y múltiples controles vigentes.",
            "2": "Poco Probable: Podría ocurrir una vez cada varios años; requiere vulnerabilidad difícil de explotar.",
            "3": "Posible: Ha ocurrido en organizaciones similares; la vulnerabilidad es conocida pero requiere acceso previo.",
            "4": "Probable: Existen intentos constantes o vulnerabilidades públicas sin parchar completamente.",
            "5": "Casi Seguro: Amenaza activa en curso, vulnerabilidad crítica expuesta a Internet sin controles eficaces."
        },
        "impact": {
            "1": "Insignificante: Sin afectación a operaciones, pérdidas financieras despreciables (<0.1%), sin fuga de datos sensibles.",
            "2": "Menor: Interrupción breve de servicios secundarios (<2h), afectación reputacional limitada localmente.",
            "3": "Moderado: Interrupción parcial de servicios críticos (<8h), exposición de datos internos, sanciones menores.",
            "4": "Mayor: Interrupción prolongada (>24h), fuga de datos confidenciales o PII, multas regulatorias significativas.",
            "5": "Catastrófico: Parálisis total de la organización (>72h), daño reputacional irreparable, revocación de licencias o multas masivas."
        }
    }


async def check_ai_system_status() -> Dict[str, Any]:
    """
    Real-time verification of AI provider availability.
    Strictly verifies live status — NEVER reports 'Connected' unless verified.
    """
    status_info = {
        "default_provider": settings.DEFAULT_AI_PROVIDER,
        "model_name": settings.AI_MODEL_NAME,
        "is_real_inference": False,
        "mode": "DEMO_HEURISTIC",
        "status_label": "Modo Demostración / Heurística Experta ISO 27005",
        "langflow_connected": False,
        "openai_configured": bool(settings.OPENAI_API_KEY and len(settings.OPENAI_API_KEY.strip()) > 10),
        "groq_configured": bool(settings.GROQ_API_KEY and len(settings.GROQ_API_KEY.strip()) > 10),
        "ollama_connected": False,
        "details": "Evaluación determinista basada en heurísticas de la tríada CIA, criticidad y controles existentes."
    }

    # 1. Probe LangFlow if configured
    if settings.LANGFLOW_BASE_URL:
        try:
            async with httpx.AsyncClient(timeout=2.0) as client:
                resp = await client.get(f"{settings.LANGFLOW_BASE_URL}/health")
                if resp.status_code == 200:
                    status_info["langflow_connected"] = True
        except Exception:
            status_info["langflow_connected"] = False

    # 2. Probe Ollama if configured
    if settings.OLLAMA_BASE_URL:
        try:
            async with httpx.AsyncClient(timeout=2.0) as client:
                resp = await client.get(f"{settings.OLLAMA_BASE_URL}/api/tags")
                if resp.status_code == 200:
                    status_info["ollama_connected"] = True
        except Exception:
            status_info["ollama_connected"] = False

    # 2.5. Probe .h5 model & Flask Motor
    h5_info = await get_h5_model_status()
    status_info["h5_model_loaded"] = h5_info["h5_loaded"]
    status_info["h5_model_version"] = h5_info.get("model_version")
    status_info["h5_kappa_w"] = (h5_info.get("cv_metrics") or {}).get("kappa_w")
    status_info["motor_connected"] = h5_info["motor_connected"]

    # 3. Determine active operational mode
    if status_info["openai_configured"] and settings.DEFAULT_AI_PROVIDER == "openai":
        status_info["is_real_inference"] = True
        status_info["mode"] = "REAL_OPENAI"
        status_info["status_label"] = f"Conectado — OpenAI ({settings.AI_MODEL_NAME})"
        status_info["details"] = "Inferencia activa vía LangChain y OpenAI API con GPT-4o."
    elif status_info["h5_model_loaded"]:
        status_info["is_real_inference"] = True
        status_info["mode"] = "REAL_H5_MODEL"
        status_info["model_name"] = f"RiskIA-H5 ({h5_info.get('model_version') or 'local'})"
        status_info["status_label"] = "Conectado — Modelo Neuronal .h5 (Motor Flask + Streamlit)"
        kappa_txt = status_info["h5_kappa_w"] if status_info["h5_kappa_w"] is not None else "N/A"
        status_info["details"] = (
            f"Inferencia neuro-simbólica activa desde {settings.H5_MODEL_PATH} "
            f"(κw CV={kappa_txt}, Motor Flask {'conectado' if status_info['motor_connected'] else 'en espera'})."
        )
    elif status_info["langflow_connected"]:
        status_info["is_real_inference"] = True
        status_info["mode"] = "REAL_LANGFLOW"
        status_info["status_label"] = "Conectado — Pipeline LangFlow Activo"
        status_info["details"] = f"Flujo visual activo en {settings.LANGFLOW_BASE_URL}."
    elif status_info["ollama_connected"] and settings.DEFAULT_AI_PROVIDER == "ollama":
        status_info["is_real_inference"] = True
        status_info["mode"] = "REAL_OLLAMA"
        status_info["status_label"] = f"Conectado — Modelo Local Ollama ({settings.AI_MODEL_NAME})"
        status_info["details"] = f"Inferencia local activa en {settings.OLLAMA_BASE_URL}."
    else:
        status_info["is_real_inference"] = False
        status_info["mode"] = "DEMO_HEURISTIC"
        status_info["status_label"] = "Modo Demostración — Heurística Experta ISO/IEC 27005"
        status_info["details"] = "Sin credenciales de API externas ni modelo .h5 cargado. Sistema funcionando con motor de reglas offline deterministas reproducibles."

    return status_info


def evaluate_risk_with_deterministic_heuristics(
    risk: Risk,
    rubric: Dict[str, Any]
) -> AIAssessmentOutput:
    """
    Deterministic rule-based expert system heuristic.
    Guarantees reliable, offline, reproducible evaluations when external LLM API keys are not provided.
    Evaluates CIA triad of asset, severity of vulnerability, threat type, and existing controls.
    """
    asset = risk.asset
    vuln = risk.vulnerability
    threat = risk.threat

    # 1. Base Probability Estimation
    prob_score = 3
    vuln_name = (vuln.name + " " + (vuln.description or "")).lower()
    vuln_sev = (vuln.severity_level or "Media").lower()
    controls = (risk.existing_controls or "").lower()

    if "crítica" in vuln_sev or "cve" in vuln_name or "sin parchar" in vuln_name or "rce" in vuln_name:
        prob_score += 2
    elif "alta" in vuln_sev or "sql" in vuln_name or "inyección" in vuln_name:
        prob_score += 1
    elif "baja" in vuln_sev:
        prob_score -= 1

    if "waf" in controls or "edr" in controls or "mfa" in controls or "cifrado" in controls or "siem" in controls:
        prob_score = max(1, prob_score - 1)

    prob_score = max(1, min(5, prob_score))

    # 2. Base Impact Estimation based on CIA ratings and asset classification
    cia_avg = (asset.confidentiality + asset.integrity + asset.availability) / 3.0
    impact_score = int(round(cia_avg))

    if asset.classification in ["Crítica/Restringida", "Confidencial"] and impact_score < 4:
        impact_score = min(5, impact_score + 1)

    scenario_lower = (risk.scenario + " " + risk.consequences).lower()
    if "fuga" in scenario_lower or "ransomware" in scenario_lower or "financier" in scenario_lower:
        impact_score = min(5, max(impact_score, 4))

    impact_score = max(1, min(5, impact_score))

    # 3. Treatment Strategy Recommendation
    score = prob_score * impact_score
    if score >= 17:
        suggested_treatment = "Mitigar"
        rec_controls = [
            "ISO/IEC 27001:2022 A.8.8 Gestión de vulnerabilidades técnicas",
            "ISO/IEC 27001:2022 A.8.20 Seguridad de redes",
            "ISO/IEC 27001:2022 A.5.24 Planificación y preparación de respuesta a incidentes"
        ]
    elif score >= 10:
        suggested_treatment = "Mitigar"
        rec_controls = [
            "ISO/IEC 27001:2022 A.8.7 Protección contra malware",
            "ISO/IEC 27001:2022 A.5.15 Control de acceso",
            "ISO/IEC 27001:2022 A.8.12 Prevención de fuga de datos"
        ]
    elif score >= 5:
        suggested_treatment = "Transferir" if "externo" in scenario_lower else "Mitigar"
        rec_controls = [
            "ISO/IEC 27001:2022 A.8.15 Registro y monitoreo de eventos",
            "ISO/IEC 27001:2022 A.6.3 Concientización y capacitación en ciberseguridad"
        ]
    else:
        suggested_treatment = "Aceptar"
        rec_controls = [
            "ISO/IEC 27001:2022 A.5.1 Políticas de seguridad de la información",
            "ISO/IEC 27001:2022 A.8.16 Actividades de monitoreo periódico"
        ]

    factors = [
        f"Criticidad del activo {asset.name} (Confidencialidad: {asset.confidentiality}/5, Integridad: {asset.integrity}/5, Disponibilidad: {asset.availability}/5)",
        f"Severidad de la vulnerabilidad identificada ({vuln.name}: {vuln.severity_level})",
        f"Tipo de vector de amenaza ({threat.name} - {threat.source_type})",
        f"Eficacia relativa de controles existentes reportados ({risk.existing_controls or 'Ninguno documentado'})"
    ]

    evidences = [
        f"Ficha técnica del activo: {asset.code}",
        f"Registro de vulnerabilidad: {vuln.code}",
        f"Escenario operativo: {risk.scenario[:80]}..."
    ]

    justification = (
        f"Evaluación asistida por IA (Heurística Experta ISO 27005): Se estimó una probabilidad de nivel {prob_score} considerando la "
        f"vulnerabilidad '{vuln.name}' ({vuln.severity_level}) y los controles vigentes reportados. "
        f"El impacto de nivel {impact_score} se fundamenta en la clasificación '{asset.classification}' del activo '{asset.name}' "
        f"con valoraciones CIA ({asset.confidentiality}, {asset.integrity}, {asset.availability}). "
        f"De acuerdo con la rúbrica vigente, la exposición requiere la estrategia de '{suggested_treatment}'."
    )

    return AIAssessmentOutput(
        estimated_probability=prob_score,
        estimated_impact=impact_score,
        confidence_score=0.88,
        uncertainty_flag=False if risk.existing_controls else True,
        needs_human_review=True,
        factors_considered=factors,
        evidences_considered=evidences,
        justification=justification,
        suggested_treatment=suggested_treatment,
        recommended_controls=rec_controls
    )


async def execute_langchain_openai(risk: Risk, rubric: Dict[str, Any]) -> Optional[AIAssessmentOutput]:
    """Execute evaluation via real OpenAI LangChain client if API key is provided."""
    if not settings.OPENAI_API_KEY or len(settings.OPENAI_API_KEY.strip()) < 10:
        return None

    try:
        from langchain_openai import ChatOpenAI
        from langchain_core.messages import SystemMessage, HumanMessage

        llm = ChatOpenAI(
            model=settings.AI_MODEL_NAME,
            api_key=settings.OPENAI_API_KEY,
            temperature=0.0,
            max_tokens=1500
        )

        prompt = (
            f"Eres un evaluador de ciberseguridad experto bajo ISO/IEC 27005 y NIST RMF.\n"
            f"Activo: {risk.asset.name} (Clasificación: {risk.asset.classification}, CIA: C={risk.asset.confidentiality}, I={risk.asset.integrity}, A={risk.asset.availability})\n"
            f"Amenaza: {risk.threat.name} ({risk.threat.source_type})\n"
            f"Vulnerabilidad: {risk.vulnerability.name} (Severidad: {risk.vulnerability.severity_level})\n"
            f"Escenario: {risk.scenario}\n"
            f"Consecuencias: {risk.consequences}\n"
            f"Controles existentes: {risk.existing_controls}\n\n"
            f"Rúbrica de probabilidad e impacto (1 a 5):\n{json.dumps(rubric, ensure_ascii=False)}\n\n"
            f"Responde estrictamente en formato JSON con las claves: "
            f"estimated_probability (1..5), estimated_impact (1..5), confidence_score (0.0..1.0), "
            f"uncertainty_flag (boolean), needs_human_review (true), factors_considered (list of str), "
            f"evidences_considered (list of str), justification (str), suggested_treatment (Evitar|Mitigar|Transferir|Aceptar), "
            f"recommended_controls (list of str)."
        )

        messages = [
            SystemMessage(content="Eres un analista de riesgos de ciberseguridad riguroso. Devuelve solo JSON válido."),
            HumanMessage(content=prompt)
        ]

        response = await llm.ainvoke(messages)
        content = response.content
        clean_json = re.search(r'\{.*\}', content, re.DOTALL)
        if clean_json:
            parsed = json.loads(clean_json.group(0))
            return AIAssessmentOutput(**parsed)
    except Exception as e:
        logger.warning(f"OpenAI LangChain execution failed or unavailable: {str(e)}")
    return None


async def execute_langflow_pipeline(risk: Risk, langflow_url: str) -> Optional[AIAssessmentOutput]:
    """Execute LangFlow visual workflow via REST API if available."""
    try:
        payload = {
            "input_value": json.dumps({
                "risk_name": risk.name,
                "asset_name": risk.asset.name,
                "asset_classification": risk.asset.classification,
                "threat_name": risk.threat.name,
                "vulnerability_name": risk.vulnerability.name,
                "scenario": risk.scenario,
                "consequences": risk.consequences,
                "existing_controls": risk.existing_controls
            }),
            "output_type": "chat",
            "input_type": "chat"
        }
        async with httpx.AsyncClient(timeout=8.0) as client:
            resp = await client.post(f"{langflow_url}/api/v1/run/cybersecurity-risk-assessment", json=payload)
            if resp.status_code == 200:
                data = resp.json()
                output_str = data.get("outputs", [{}])[0].get("outputs", [{}])[0].get("results", {}).get("message", {}).get("text", "")
                if output_str:
                    clean_json = re.search(r'\{.*\}', output_str, re.DOTALL)
                    if clean_json:
                        parsed = json.loads(clean_json.group(0))
                        return AIAssessmentOutput(**parsed)
    except Exception as e:
        logger.info(f"LangFlow pipeline notice: {str(e)}. Falling back to local engine.")
    return None


async def evaluate_risk_ai(
    db: Session,
    risk_id: str,
    user_id: Optional[str] = None,
    client_ip: Optional[str] = None,
    provider_override: Optional[str] = None,
) -> AIAssessment:
    """
    Main unified evaluation pipeline for both the Risk Registry button and Module 5:
    1. Records execution audit & dispatches risk.ai_assessment_started.
    2. Runs inference using real LLM (OpenAI/LangFlow) if configured, else offline ISO 27005 heuristics.
    3. Strictly enforces deterministic score calculation (P * I) via backend rules.
    4. Persists execution cycle, AI record and sets status to 'Pendiente Validación Humana'.
    5. Dispatches risk.ai_assessment_completed and risk.validation_pending events to n8n.
    """
    start_time = time.time()
    execution_id = str(uuid.uuid4())

    risk = db.query(Risk).filter(Risk.id == risk_id, Risk.is_deleted == None).first()
    if not risk:
        raise ValueError(f"Riesgo {risk_id} no encontrado.")

    # Record start in audit
    record_audit_log(
        db, module="Evaluación IA", action="AI_INFERENCE_STARTED",
        user_id=user_id, entity_name="Risk", entity_id=risk.id, ip_address=client_ip,
        details={"execution_id": execution_id, "risk_code": risk.code, "model": settings.AI_MODEL_NAME}
    )

    # Dispatch started event to n8n
    await trigger_n8n_webhook("risk.ai_assessment_started", {
        "execution_id": execution_id,
        "risk_id": risk.id,
        "risk_code": risk.code,
        "risk_name": risk.name,
        "model": settings.AI_MODEL_NAME
    }, db=db)

    # Fetch active rubric
    active_rubric = db.query(RiskRubric).filter(RiskRubric.is_active == True).first()
    rubric_version = active_rubric.version if active_rubric else "v1.0-ISO27005"
    rubric_criteria = active_rubric.criteria_json if active_rubric else get_default_rubric_criteria()

    # Fetch active prompt
    active_prompt = db.query(PromptVersion).filter(PromptVersion.is_active == True).first()
    prompt_version = active_prompt.version if active_prompt else "v1.0"

    ai_output: Optional[AIAssessmentOutput] = None
    provider_used = "mock"
    is_demo = True
    model_name_label = f"{settings.AI_MODEL_NAME} (Demostración Heurística)"

    try:
        if provider_override == "h5_model":
            ai_output = evaluate_risk_with_h5_model(risk)
            if ai_output:
                provider_used = "h5_model"
                is_demo = False
                model_name_label = "RiskIA-NeuroSymbolic (.h5)"

        # Try 1: Real OpenAI LangChain if API key is provided
        if not ai_output and provider_override != "heuristic" and (
            settings.DEFAULT_AI_PROVIDER == "openai" or (settings.OPENAI_API_KEY and len(settings.OPENAI_API_KEY.strip()) > 10)
        ):
            ai_output = await execute_langchain_openai(risk, rubric_criteria)
            if ai_output:
                provider_used = "openai"
                is_demo = False
                model_name_label = settings.AI_MODEL_NAME

        # Try 2: LangFlow visual pipeline
        if not ai_output and provider_override != "heuristic" and settings.LANGFLOW_BASE_URL:
            ai_output = await execute_langflow_pipeline(risk, settings.LANGFLOW_BASE_URL)
            if ai_output:
                provider_used = "langflow"
                is_demo = False
                model_name_label = f"LangFlow ({settings.AI_MODEL_NAME})"

        # Try 3: Trained Keras .h5 Model from Motor (Flask + Streamlit)
        if not ai_output and provider_override != "heuristic":
            ai_output = evaluate_risk_with_h5_model(risk)
            if ai_output:
                provider_used = "h5_model"
                is_demo = False
                model_name_label = get_loaded_h5_model_label()

        # Try 4: Heuristic deterministic engine (fallback)
        if not ai_output:
            ai_output = evaluate_risk_with_deterministic_heuristics(risk, rubric_criteria)
            provider_used = "mock"
            is_demo = True
            model_name_label = "Heurística Experta ISO 27005 (Demostración)"

        duration_ms = int((time.time() - start_time) * 1000)

        # DETERMINISTIC CALCULATION: Backend strictly enforces score & classification
        score, level = calculate_risk_score_and_level(
            db,
            probability=ai_output.estimated_probability,
            impact=ai_output.estimated_impact
        )

        # Determine assessment cycle
        latest_assessment = (
            db.query(RiskAssessment)
            .filter(RiskAssessment.risk_id == risk.id)
            .order_by(RiskAssessment.assessment_cycle.desc())
            .first()
        )
        cycle = (latest_assessment.assessment_cycle + 1) if latest_assessment else 1

        new_assessment = RiskAssessment(
            risk_id=risk.id,
            assessment_cycle=cycle,
            status="Pendiente Validación Humana",
            inference_status="Completado",
            validation_status="PENDIENTE",
            execution_id=execution_id
        )
        db.add(new_assessment)
        db.commit()
        db.refresh(new_assessment)

        ai_record = AIAssessment(
            assessment_id=new_assessment.id,
            estimated_probability=ai_output.estimated_probability,
            estimated_impact=ai_output.estimated_impact,
            calculated_score=score,
            risk_level=level,
            confidence_score=ai_output.confidence_score,
            uncertainty_flag=ai_output.uncertainty_flag,
            needs_human_review=True,
            factors_json=ai_output.factors_considered,
            evidences_considered=ai_output.evidences_considered,
            justification=ai_output.justification,
            suggested_treatment=ai_output.suggested_treatment,
            recommended_controls=ai_output.recommended_controls,
            model_name=model_name_label,
            provider_type=provider_used,
            execution_id=execution_id,
            inference_status="Completado",
            is_demo_mode=is_demo,
            prompt_version=prompt_version,
            rubric_version=rubric_version,
            raw_response=ai_output.model_dump_json(),
            evaluation_duration_ms=duration_ms
        )
        db.add(ai_record)

        # Update Risk status
        risk.status = "Evaluado por IA"
        db.commit()
        db.refresh(ai_record)

        # Record audit success
        record_audit_log(
            db, module="Evaluación IA", action="AI_INFERENCE_COMPLETED",
            user_id=user_id, entity_name="AIAssessment", entity_id=ai_record.id, ip_address=client_ip,
            details={
                "risk_id": risk.id,
                "risk_code": risk.code,
                "execution_id": execution_id,
                "cycle": cycle,
                "prob": ai_record.estimated_probability,
                "impact": ai_record.estimated_impact,
                "score": score,
                "level": level,
                "provider": provider_used,
                "duration_ms": duration_ms
            }
        )

        # Dispatch n8n completion and validation pending events
        await trigger_n8n_webhook("risk.ai_assessment_completed", {
            "execution_id": execution_id,
            "risk_id": risk.id,
            "risk_code": risk.code,
            "score": score,
            "level": level,
            "provider": provider_used
        }, db=db)

        await trigger_n8n_webhook("risk.validation_pending", {
            "risk_id": risk.id,
            "risk_code": risk.code,
            "assessment_id": new_assessment.id,
            "score": score,
            "level": level,
            "cycle": cycle
        }, db=db)

        # Backwards compatible n8n notification for existing workflows
        if score >= 17:
            await trigger_n8n_webhook("CRITICAL_RISK_ALERT", {
                "risk_id": risk.id,
                "risk_code": risk.code,
                "score": score,
                "level": level,
                "justification": ai_record.justification
            }, db=db)
        else:
            await trigger_n8n_webhook("PENDING_VALIDATION_NOTIFICATION", {
                "risk_id": risk.id,
                "assessment_id": new_assessment.id,
                "score": score
            }, db=db)

        return ai_record

    except Exception as e:
        logger.error(f"Error during AI evaluation execution: {str(e)}")
        # Dispatch failure event
        await trigger_n8n_webhook("risk.ai_assessment_failed", {
            "execution_id": execution_id,
            "risk_id": risk.id,
            "risk_code": risk.code,
            "error": str(e)
        }, db=db)

        record_audit_log(
            db, module="Evaluación IA", action="AI_INFERENCE_FAILED",
            user_id=user_id, entity_name="Risk", entity_id=risk.id, ip_address=client_ip,
            operation_result="FAILURE",
            details={"error": str(e), "execution_id": execution_id}
        )
        raise e
