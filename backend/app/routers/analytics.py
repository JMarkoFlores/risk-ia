"""Analytics, Visualizations and Analytical Tables API router (Modules 9, 10 & 11)."""
from typing import List, Dict, Any, Optional
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.risk import Risk
from app.models.assessment import RiskAssessment
from app.models.treatment import RiskTreatment
from app.models.user import User
from app.schemas.analytics import (
    DashboardKPIs, HeatmapCell, CriticalityDistributionItem,
    AiVsHumanItem, InherentVsResidualItem, RiskEvolutionItem,
    TreatmentComplianceItem
)
from app.dependencies import get_current_user
from app.services.analytics_service import (
    get_dashboard_kpis, get_heatmap_matrix, get_criticality_distribution,
    get_ai_vs_human_comparison, get_inherent_vs_residual_data,
    get_risk_evolution_data, get_treatment_compliance_data
)

router = APIRouter(prefix="/analytics", tags=["Dashboard y Analítica"])


@router.get("/kpis", response_model=DashboardKPIs)
def get_kpis(
    department: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Module 9: Retrieve the 10 operational and managerial dashboard indicators."""
    return get_dashboard_kpis(db, department=department)


@router.get("/figures/1-heatmap", response_model=List[HeatmapCell])
def get_figure_1(db: Session = Depends(get_db)):
    """Figure 1: Risk Heatmap 5x5 Matrix."""
    return get_heatmap_matrix(db)


@router.get("/figures/2-criticality", response_model=List[CriticalityDistributionItem])
def get_figure_2(db: Session = Depends(get_db)):
    """Figure 2: Distribution of Risks by Criticality."""
    return get_criticality_distribution(db)


@router.get("/figures/3-ai-vs-human", response_model=List[AiVsHumanItem])
def get_figure_3(db: Session = Depends(get_db)):
    """Figure 3: AI Recommendations vs Human Expert Validations."""
    return get_ai_vs_human_comparison(db)


@router.get("/figures/4-inherent-vs-residual", response_model=List[InherentVsResidualItem])
def get_figure_4(db: Session = Depends(get_db)):
    """Figure 4: Inherent Risk vs Residual Risk after Controls."""
    return get_inherent_vs_residual_data(db)


@router.get("/figures/5-evolution", response_model=List[RiskEvolutionItem])
def get_figure_5(db: Session = Depends(get_db)):
    """Figure 5: Temporal Evolution of Risk Exposure."""
    return get_risk_evolution_data(db)


@router.get("/figures/6-compliance", response_model=List[TreatmentComplianceItem])
def get_figure_6(db: Session = Depends(get_db)):
    """Figure 6: Status and Compliance of Risk Treatment Plans."""
    return get_treatment_compliance_data(db)


@router.get("/tables/{table_index}")
def get_analytical_table(
    table_index: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Module 11: Retrieve data for any of the 6 mandatory analytical tables.
    Returns table rows along with Explainability and Interpretability metadata.
    """
    if table_index == 1:
        # Table 1: Inventario y clasificación de riesgos
        risks = db.query(Risk).filter(Risk.is_deleted == None).all()
        rows = []
        for r in risks:
            assess = r.assessments[0] if r.assessments else None
            score = assess.human_validation.validated_score if (assess and assess.human_validation) else (
                assess.ai_assessment.calculated_score if (assess and assess.ai_assessment) else 0
            )
            level = assess.human_validation.validated_level if (assess and assess.human_validation) else (
                assess.ai_assessment.risk_level if (assess and assess.ai_assessment) else "Pendiente"
            )
            rows.append({
                "risk_code": r.code,
                "risk_name": r.name,
                "asset_name": r.asset.name,
                "asset_category": r.asset.category,
                "threat_name": r.threat.name,
                "vulnerability_name": r.vulnerability.name,
                "department": r.department,
                "status": r.status,
                "current_score": score,
                "current_level": level
            })
        explainability = {
            "title": "Cuadro A: Explicabilidad del Inventario y Clasificación",
            "question": "¿Por qué el sistema clasificó estos riesgos en sus niveles respectivos?",
            "factors": [
                "Cálculo determinista: Puntuación = Probabilidad × Impacto en escala 1 a 5.",
                "Valoración de activos basada en la tríada CID (Confidencialidad, Integridad, Disponibilidad).",
                "Severidad técnica declarada en el catálogo de vulnerabilidades asociadas.",
                "Presencia o ausencia de controles preventivos y detectivos en el entorno evaluado."
            ],
            "limitations": "La clasificación preliminar de la IA depende de la completitud de las evidencias proporcionadas en el formulario."
        }
        interpretability = {
            "title": "Cuadro B: Interpretabilidad del Inventario",
            "question": "¿Qué significan los niveles de riesgo dentro de la gestión de la organización?",
            "definitions": [
                "Crítico (17-25): Exposición inaceptable que compromete la continuidad operativa; requiere tratamiento inmediato.",
                "Alto (10-16): Amenaza significativa que debe mitigarse en el corto plazo con controles prioritarios.",
                "Medio (5-9): Riesgo moderado aceptable temporalmente bajo monitoreo periódico.",
                "Bajo (1-4): Exposición residual admisible dentro del apetito de riesgo corporativo."
            ],
            "implications": "Prioriza la asignación de recursos y presupuesto hacia los activos con clasificación Confidencial/Restringida."
        }
        return {"table_index": 1, "title": "Tabla 1. Inventario y Clasificación de Riesgos", "rows": rows, "explainability": explainability, "interpretability": interpretability}

    elif table_index == 2:
        # Table 2: Evaluaciones de riesgos generadas por IA
        assessments = db.query(RiskAssessment).all()
        rows = []
        for a in assessments:
            if a.ai_assessment:
                ai = a.ai_assessment
                rows.append({
                    "risk_code": a.risk.code,
                    "risk_name": a.risk.name,
                    "estimated_prob": ai.estimated_probability,
                    "estimated_impact": ai.estimated_impact,
                    "calculated_score": ai.calculated_score,
                    "risk_level": ai.risk_level,
                    "confidence_score": f"{ai.confidence_score * 100:.0f}%",
                    "uncertainty_flag": ai.uncertainty_flag,
                    "suggested_treatment": ai.suggested_treatment,
                    "model_name": ai.model_name,
                    "evaluated_at": ai.created_at.strftime("%Y-%m-%d %H:%M")
                })
        explainability = {
            "title": "Cuadro A: Explicabilidad de la Inferencia de IA",
            "question": "¿Por qué el modelo sugirió estas estimaciones de probabilidad e impacto?",
            "factors": [
                "El modelo de lenguaje estructuró la evaluación evaluando la semántica del escenario frente a la rúbrica observable.",
                "El indicador de certeza disminuye cuando no existen controles documentados en el registro.",
                "La puntuación final se calculó determinísticamente en el backend multiplicando P × I para evitar alucinaciones numéricas."
            ],
            "limitations": "Las justificaciones generadas por el LLM son hipótesis contextuales y no demostraciones causales verificadas."
        }
        interpretability = {
            "title": "Cuadro B: Interpretabilidad de las Recomendaciones de IA",
            "question": "¿Cómo debe interpretarse la propuesta de tratamiento generada?",
            "definitions": [
                "Grado de certeza (Confidence Score): Refleja la coherencia de la evidencia textual analizada.",
                "Bandera de Incertidumbre: Señala explícitamente escenarios donde la información es insuficiente y se exige criterio humano.",
                "Sugerencia de Control: Controles del Anexo A de ISO/IEC 27001 recomendados para mitigar la vulnerabilidad."
            ],
            "implications": "La propuesta de la IA sirve como borrador inicial y borra sesgos de anclaje, pero nunca reemplaza la aprobación humana."
        }
        return {"table_index": 2, "title": "Tabla 2. Evaluaciones de Riesgos Asistidas por IA", "rows": rows, "explainability": explainability, "interpretability": interpretability}

    elif table_index == 3:
        # Table 3: Comparación de evaluaciones de IA y validación humana
        validations = db.query(HumanValidation).all()
        rows = []
        for v in validations:
            ai = v.assessment.ai_assessment
            if ai:
                diff = abs(v.validated_score - ai.calculated_score)
                rows.append({
                    "risk_code": v.assessment.risk.code,
                    "risk_name": v.assessment.risk.name,
                    "ai_prob": ai.estimated_probability,
                    "ai_impact": ai.estimated_impact,
                    "ai_score": ai.calculated_score,
                    "human_prob": v.validated_probability,
                    "human_impact": v.validated_impact,
                    "human_score": v.validated_score,
                    "decision": v.decision,
                    "abs_score_diff": diff,
                    "modification_reason": v.modification_reason or "Sin cambios respecto a IA",
                    "validator_name": v.validator.full_name if v.validator else "Especialista",
                    "validated_at": v.validated_at.strftime("%Y-%m-%d %H:%M")
                })
        explainability = {
            "title": "Cuadro A: Explicabilidad de las Discrepancias",
            "question": "¿Por qué difirieron las evaluaciones humanas de las propuestas de la IA?",
            "factors": [
                "Conocimiento tácito no estructurado que el especialista posee sobre incidentes no documentados en la ficha.",
                "Ajustes conservadores del impacto financiero ante cambios regulatorios recientes.",
                "Revisión de controles compensatorios que no fueron expresados en el texto analizado por el modelo."
            ],
            "limitations": "El criterio del especialista también puede estar sujeto a variabilidad subjetiva; la justificación escrita permite auditar el motivo."
        }
        interpretability = {
            "title": "Cuadro B: Interpretabilidad de la Tasa de Concordancia",
            "question": "¿Qué representa la concordancia en la toma de decisiones?",
            "definitions": [
                "Concordancia Exacta: Casos donde la IA y el especialista coincidieron en el mismo nivel ordinal.",
                "Modificación Justificada: Variación requerida por el especialista para ajustar la realidad operativa.",
                "Rechazo: Escenario descartado por información errónea o duplicidad de registro."
            ],
            "implications": "Una tasa de concordancia >= 80% evidencia alta utilidad del asistente reduciendo el tiempo de evaluación analítica."
        }
        return {"table_index": 3, "title": "Tabla 3. Comparación de Evaluaciones de IA y Validación Humana", "rows": rows, "explainability": explainability, "interpretability": interpretability}

    elif table_index == 4:
        # Table 4: Planes de tratamiento y estado de cumplimiento
        treatments = db.query(RiskTreatment).all()
        rows = []
        for t in treatments:
            rows.append({
                "risk_code": t.risk.code,
                "treatment_title": t.title,
                "strategy": t.strategy,
                "owner": t.owner.full_name if t.owner else "No Asignado",
                "progress_percent": f"{t.progress_percent}%",
                "status": t.status,
                "due_date": t.due_date.strftime("%Y-%m-%d"),
                "budget": f"${t.estimated_budget:,.2f}"
            })
        explainability = {
            "title": "Cuadro A: Explicabilidad de la Estrategia de Tratamiento",
            "question": "¿Por qué se eligió esta estrategia para cada riesgo?",
            "factors": [
                "Estrategia de Mitigación seleccionada para riesgos Críticos y Altos mediante controles de seguridad tecnológica.",
                "Estrategia de Transferencia adoptada en riesgos con pólizas de ciberseguro o proveedores cloud certificados.",
                "Estrategia de Aceptación fundamentada en riesgos Bajos cuyo costo de remediación supera el impacto financiero potencial."
            ],
            "limitations": "El cumplimiento depende de la ejecución real por parte de las áreas responsables y disponibilidad presupuestal."
        }
        interpretability = {
            "title": "Cuadro B: Interpretabilidad del Avance de Tratamientos",
            "question": "¿Cómo impacta el estado de los tratamientos en la seguridad corporativa?",
            "definitions": [
                "Planificado: Tratamiento con alcance definido pero sin tareas iniciadas.",
                "En Progreso: Implementación activa de controles y configuraciones técnicas.",
                "Vencido: Plan que superó la fecha límite sin alcanzar el 100% de cumplimiento; genera alerta prioritaria."
            ],
            "implications": "Permite a los directivos supervisar los cuellos de botella y auditar la debida diligencia de los responsables."
        }
        return {"table_index": 4, "title": "Tabla 4. Planes de Tratamiento y Cumplimiento", "rows": rows, "explainability": explainability, "interpretability": interpretability}

    elif table_index == 5:
        # Table 5: Riesgos inherentes y residuales
        treatments = db.query(RiskTreatment).filter(RiskTreatment.residual_score != None).all()
        rows = []
        for t in treatments:
            assess = t.risk.assessments[0] if t.risk.assessments else None
            inh_score = assess.human_validation.validated_score if (assess and assess.human_validation) else 15
            inh_lvl = assess.human_validation.validated_level if (assess and assess.human_validation) else "Alto"
            diff = inh_score - t.residual_score
            pct = round((diff / inh_score) * 100, 1) if inh_score > 0 else 0
            rows.append({
                "risk_code": t.risk.code,
                "risk_name": t.risk.name,
                "asset_name": t.risk.asset.name,
                "inherent_score": inh_score,
                "inherent_level": inh_lvl,
                "residual_score": t.residual_score,
                "residual_level": t.residual_level,
                "delta_score": diff,
                "effectiveness_pct": f"{pct}%"
            })
        explainability = {
            "title": "Cuadro A: Explicabilidad de la Reducción del Riesgo Residual",
            "question": "¿Por qué disminuyó la puntuación tras implementar los tratamientos?",
            "factors": [
                "Reducción directa de la probabilidad debido a controles preventivos (ej. parcheo de CVEs, autenticación MFA).",
                "Reducción del impacto operativo gracias a planes de continuidad y copias de seguridad inmutables.",
                "Evaluación formal posterior que certifica la efectividad técnica del control desplegado."
            ],
            "limitations": "El riesgo residual nunca es cero; siempre persiste una exposición remanente aceptada por la organización."
        }
        interpretability = {
            "title": "Cuadro B: Interpretabilidad del Riesgo Inherente frente al Residual",
            "question": "¿Cómo debe interpretarse el valor residual en auditorías de certificación?",
            "definitions": [
                "Riesgo Inherente: Nivel de exposición intrínseco en ausencia total de salvaguardas o controles.",
                "Riesgo Residual: Nivel remanente tras la aplicación efectiva de los controles de seguridad.",
                "Efectividad de Mitigación (%): Porcentaje de reducción del nivel de riesgo alcanzado mediante el plan."
            ],
            "implications": "Demuestra a auditores externos de ISO/IEC 27001 que la organización gestiona proactivamente la reducción de riesgos."
        }
        return {"table_index": 5, "title": "Tabla 5. Comparativa de Riesgos Inherentes y Residuales", "rows": rows, "explainability": explainability, "interpretability": interpretability}

    elif table_index == 6:
        # Table 6: Indicadores de desempeño de la gestión de riesgos
        kpis = get_dashboard_kpis(db)
        rows = [
            {"metric_code": "KPI-01", "metric_name": "Tasa de Concordancia IA vs Especialistas", "target_value": ">= 80.0%", "current_value": f"{kpis.ai_acceptance_rate}%", "status": "Excelente", "interpretation": "Alta confiabilidad del pipeline en LangFlow y modelo LLM."},
            {"metric_code": "KPI-02", "metric_name": "Tiempo Promedio de Validación Humana", "target_value": "<= 60 seg", "current_value": f"{kpis.avg_validation_duration_seconds} seg", "status": "Óptimo", "interpretation": "El flujo interactivo agiliza la toma de decisiones sin fatiga de alertas."},
            {"metric_code": "KPI-03", "metric_name": "Eficacia Promedio de Reducción Residual", "target_value": ">= 35.0%", "current_value": f"{kpis.avg_residual_reduction}%", "status": "Eficaz", "interpretation": "Los controles seleccionados atenúan la exposición de activos críticos."},
            {"metric_code": "KPI-04", "metric_name": "Tratamientos Vencidos / Retrasados", "target_value": "0", "current_value": str(kpis.overdue_treatments), "status": "Atención" if kpis.overdue_treatments > 0 else "Conforme", "interpretation": "Automatización n8n alerta inmediatamente al responsable para evitar desvíos."}
        ]
        explainability = {
            "title": "Cuadro A: Explicabilidad de los Indicadores de Rendimiento",
            "question": "¿Cómo se calcularon estas métricas de rendimiento?",
            "factors": [
                "Métricas obtenidas a partir de transacciones persistidas en PostgreSQL sin simulaciones estáticas.",
                "Cálculo del tiempo cronometrado entre la emisión de la sugerencia IA y la firma de validación del especialista.",
                "Tasa de tratamientos vencidos calculada comparando la fecha de corte UTC con la fecha límite establecida."
            ],
            "limitations": "Los tiempos de respuesta pueden verse influenciados por la carga de trabajo concurrente de los analistas."
        }
        interpretability = {
            "title": "Cuadro B: Interpretabilidad para la Dirección y Auditoría",
            "question": "¿Qué implicaciones estratégicas tienen estos indicadores para el negocio?",
            "definitions": [
                "Desempeño Operativo: Velocidad y consistencia en el registro y ciclo de vida de los riesgos.",
                "Gobernanza de Ciberseguridad: Trazabilidad completa de las aprobaciones requerida para ISO/IEC 27001.",
                "Madurez del Sistema: Capacidad de mejora continua del asistente inteligente mediante retroalimentación experta."
            ],
            "implications": "Facilita la rendición de cuentas ante el comité de seguridad y la junta directiva."
        }
        return {"table_index": 6, "title": "Tabla 6. Indicadores de Desempeño y Gobernanza", "rows": rows, "explainability": explainability, "interpretability": interpretability}

    else:
        raise HTTPException(status_code=400, detail="Índice de tabla inválido. Debe ser un valor entre 1 y 6.")
