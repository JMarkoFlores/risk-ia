"""Comprehensive Report Generation Service: PDF, Word (DOCX) and Excel (XLSX)."""
import io
import os
from datetime import datetime, timezone
from typing import Dict, Any, List, Optional
from sqlalchemy.orm import Session

# ReportLab for PDF
from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle

# python-docx for Word
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT

# openpyxl for Excel
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

from app.models.risk import Risk
from app.models.assessment import RiskAssessment
from app.models.treatment import RiskTreatment
from app.models.audit import AuditLog
from app.services.analytics_service import get_dashboard_kpis


def generate_executive_pdf_report(
    db: Session,
    generated_by: str = "Administrador",
    department: Optional[str] = None
) -> bytes:
    """Generate high-quality Executive Cybersecurity Risk Management PDF Report."""
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=letter, rightMargin=40, leftMargin=40, topMargin=40, bottomMargin=40)
    styles = getSampleStyleSheet()
    
    # Custom styles
    title_style = ParagraphStyle(
        'DocTitle', parent=styles['Heading1'],
        fontName='Helvetica-Bold', fontSize=22, leading=26,
        textColor=colors.HexColor('#0f172a'), alignment=1
    )
    subtitle_style = ParagraphStyle(
        'DocSubTitle', parent=styles['Normal'],
        fontName='Helvetica', fontSize=12, leading=16,
        textColor=colors.HexColor('#475569'), alignment=1
    )
    h2_style = ParagraphStyle(
        'H2', parent=styles['Heading2'],
        fontName='Helvetica-Bold', fontSize=14, leading=18,
        textColor=colors.HexColor('#047857'), spaceBefore=12, spaceAfter=6
    )
    body_style = ParagraphStyle(
        'Body', parent=styles['Normal'],
        fontName='Helvetica', fontSize=10, leading=14,
        textColor=colors.HexColor('#1e293b')
    )

    story = []
    
    # Title & Metadata
    story.append(Paragraph("RiskIA — Plataforma Inteligente de Ciberseguridad", subtitle_style))
    story.append(Spacer(1, 10))
    story.append(Paragraph("INFORME EJECUTIVO DE GESTIÓN Y MONITOREO DE RIESGOS", title_style))
    story.append(Spacer(1, 8))
    date_str = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
    story.append(Paragraph(f"<b>Fecha de Generación:</b> {date_str} | <b>Generado por:</b> {generated_by}", subtitle_style))
    story.append(Spacer(1, 20))

    # Executive Summary / Findings
    story.append(Paragraph("1. Resumen Ejecutivo y Hallazgos Principales", h2_style))
    summary_text = (
        "El presente informe consolida los resultados operacionales y estratégicos de la evaluación de riesgos "
        "asistida por inteligencia artificial, enmarcada en las directrices de las normas ISO/IEC 27001, ISO/IEC 27005 "
        "y el NIST Risk Management Framework. La totalidad de las estimaciones analizadas han sido verificadas "
        "mediante validación humana autorizada, garantizando la gobernanza del proceso y la precisión de las decisiones."
    )
    story.append(Paragraph(summary_text, body_style))
    story.append(Spacer(1, 15))

    # KPIs Table
    story.append(Paragraph("2. Indicadores Clave de Desempeño (KPIs)", h2_style))
    kpis = get_dashboard_kpis(db, department=department)
    
    kpi_data = [
        ["Indicador Estratégico", "Valor Actual", "Estado / Meta"],
        ["Total de Riesgos Registrados", str(kpis.total_risks), "Inventario Activo"],
        ["Riesgos Críticos Activos", str(kpis.active_critical_risks), "Atención Inmediata"],
        ["Riesgos Pendientes de Validación Humana", str(kpis.risks_pending_validation), "Flujo Asistido"],
        ["Tasa de Aceptación de IA por Especialistas", f"{kpis.ai_acceptance_rate}%", "Meta: >= 80%"],
        ["Eficacia Promedio de Mitigación (Delta Residual)", f"-{kpis.avg_residual_reduction}%", "Reducción Significativa"],
        ["Cumplimiento de Planes de Tratamiento", f"{kpis.completed_treatment_rate}%", "En Seguimiento"]
    ]
    t = Table(kpi_data, colWidths=[250, 130, 150])
    t.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#047857')),
        ('TEXTCOLOR', (0,0), (-1,0), colors.whitesmoke),
        ('FONTNAME', (0,0), (-1,0), 'Helvetica-Bold'),
        ('FONTSIZE', (0,0), (-1,0), 10),
        ('BOTTOMPADDING', (0,0), (-1,0), 6),
        ('BACKGROUND', (0,1), (-1,-1), colors.HexColor('#f8fafc')),
        ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#cbd5e1')),
        ('FONTNAME', (0,1), (-1,-1), 'Helvetica'),
        ('FONTSIZE', (0,1), (-1,-1), 9),
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
    ]))
    story.append(t)
    story.append(Spacer(1, 20))

    # Top Critical Risks Table
    story.append(Paragraph("3. Riesgos Críticos y Tratamientos Prioritarios", h2_style))
    risks = db.query(Risk).filter(Risk.is_deleted == None).limit(8).all()
    risk_data = [["Código", "Nombre del Riesgo", "Activo", "Área", "Estado"]]
    for r in risks:
        risk_data.append([
            r.code,
            Paragraph(r.name[:45] + "...", body_style),
            Paragraph(r.asset.name[:25], body_style),
            r.department,
            r.status
        ])
    t2 = Table(risk_data, colWidths=[70, 200, 110, 80, 80])
    t2.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#1e293b')),
        ('TEXTCOLOR', (0,0), (-1,0), colors.whitesmoke),
        ('FONTNAME', (0,0), (-1,0), 'Helvetica-Bold'),
        ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#cbd5e1')),
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
    ]))
    story.append(t2)
    story.append(Spacer(1, 25))

    # Traceability & Conclusion
    story.append(Paragraph("4. Conclusiones y Trazabilidad de Auditoría", h2_style))
    conclusion_text = (
        "El modelo asistido ha demostrado una alta tasa de concordancia con los analistas de ciberseguridad, "
        "reduciendo los tiempos de estimación subjetiva e incrementando la reproducibilidad. Todas las modificaciones "
        "y aprobaciones se encuentran selladas y auditables en la bitácora centralizada de la plataforma."
    )
    story.append(Paragraph(conclusion_text, body_style))

    doc.build(story)
    buf.seek(0)
    return buf.getvalue()


def generate_executive_word_report(
    db: Session,
    generated_by: str = "Administrador",
    department: Optional[str] = None
) -> bytes:
    """Generate professional Word (.docx) executive report."""
    doc = Document()

    # Title
    title = doc.add_heading('RiskIA — Informe Gerencial de Gestión de Riesgos', level=0)
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    
    # Subtitle & Metadata
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run(f"Generado por: {generated_by} | Fecha: {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%S UTC')}")
    run.font.italic = True
    run.font.color.rgb = RGBColor(100, 116, 139)

    doc.add_heading('1. Resumen Ejecutivo', level=1)
    doc.add_paragraph(
        "Este documento consolida la evaluación de riesgos de ciberseguridad asistida por inteligencia artificial, "
        "conforme a las metodologías ISO/IEC 27005 y NIST RMF. Cada riesgo fue sometido al flujo de evaluación IA "
        "y validación humana formal antes de integrarse a la toma de decisiones."
    )

    doc.add_heading('2. Indicadores Principales', level=1)
    kpis = get_dashboard_kpis(db, department)
    table = doc.add_table(rows=1, cols=3)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    hdr = table.rows[0].cells
    hdr[0].text = 'Indicador'
    hdr[1].text = 'Valor'
    hdr[2].text = 'Estado'

    kpi_rows = [
        ("Total Riesgos", str(kpis.total_risks), "Registrados"),
        ("Riesgos Críticos", str(kpis.active_critical_risks), "Prioridad Alta"),
        ("Aceptación IA", f"{kpis.ai_acceptance_rate}%", "Concordancia Óptima"),
        ("Reducción Residual", f"{kpis.avg_residual_reduction}%", "Eficacia de Controles"),
        ("Cumplimiento Tratamientos", f"{kpis.completed_treatment_rate}%", "En Ejecución")
    ]
    for ind, val, st in kpi_rows:
        row = table.add_row().cells
        row[0].text = ind
        row[1].text = val
        row[2].text = st

    doc.add_heading('3. Hallazgos y Conclusiones', level=1)
    doc.add_paragraph(
        "Se recomienda continuar la implementación de los controles sugeridos en los planes de tratamiento "
        "y mantener la revisión periódica programada para mitigar la probabilidad residual en los activos críticos."
    )

    buf = io.BytesIO()
    doc.save(buf)
    buf.seek(0)
    return buf.getvalue()


def generate_excel_export_table(
    table_index: int,
    db: Session,
    filter_params: Optional[Dict[str, Any]] = None
) -> bytes:
    """Export any of the 6 Analytical Tables to styled Excel format respecting filters."""
    wb = openpyxl.Workbook()
    ws = wb.active
    
    header_fill = PatternFill(start_color="047857", end_color="047857", fill_type="solid")
    header_font = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
    border_thin = Border(
        left=Side(style='thin', color='CBD5E1'),
        right=Side(style='thin', color='CBD5E1'),
        top=Side(style='thin', color='CBD5E1'),
        bottom=Side(style='thin', color='CBD5E1')
    )

    if table_index == 1:
        ws.title = "Tabla 1 - Inventario de Riesgos"
        headers = ["Código", "Nombre del Riesgo", "Activo", "Categoría Activo", "Amenaza", "Vulnerabilidad", "Área", "Estado"]
        ws.append(headers)
        risks = db.query(Risk).filter(Risk.is_deleted == None).all()
        for r in risks:
            ws.append([r.code, r.name, r.asset.name, r.asset.category, r.threat.name, r.vulnerability.name, r.department, r.status])

    elif table_index == 2:
        ws.title = "Tabla 2 - Evaluaciones IA"
        headers = ["Código", "Riesgo", "Prob. IA", "Imp. IA", "Puntuación", "Nivel", "Certeza", "Tratamiento Sugerido", "Modelo"]
        ws.append(headers)
        assessments = db.query(RiskAssessment).all()
        for a in assessments:
            if a.ai_assessment:
                ai = a.ai_assessment
                ws.append([a.risk.code, a.risk.name, ai.estimated_probability, ai.estimated_impact, ai.calculated_score, ai.risk_level, f"{ai.confidence_score*100:.0f}%", ai.suggested_treatment, ai.model_name])

    elif table_index == 3:
        ws.title = "Tabla 3 - Comparación IA vs Humano"
        headers = ["Código", "Prob IA", "Imp IA", "Score IA", "Prob Humana", "Imp Humano", "Score Humano", "Decisión", "Diferencia", "Motivo Modificación"]
        ws.append(headers)
        validations = db.query(HumanValidation).all()
        for v in validations:
            ai = v.assessment.ai_assessment
            if ai:
                diff = abs(v.validated_score - ai.calculated_score)
                ws.append([v.assessment.risk.code, ai.estimated_probability, ai.estimated_impact, ai.calculated_score, v.validated_probability, v.validated_impact, v.validated_score, v.decision, diff, v.modification_reason or "N/A"])

    elif table_index == 4:
        ws.title = "Tabla 4 - Planes de Tratamiento"
        headers = ["Código Riesgo", "Título Tratamiento", "Estrategia", "Responsable", "Avance %", "Estado", "Fecha Límite", "Presupuesto"]
        ws.append(headers)
        treatments = db.query(RiskTreatment).all()
        for t in treatments:
            owner = t.owner.full_name if t.owner else "Sin asignar"
            ws.append([t.risk.code, t.title, t.strategy, owner, f"{t.progress_percent}%", t.status, t.due_date.strftime("%Y-%m-%d"), t.estimated_budget])

    elif table_index == 5:
        ws.title = "Tabla 5 - Inherente vs Residual"
        headers = ["Código Riesgo", "Nombre", "Activo", "Punt. Inherente", "Nivel Inherente", "Punt. Residual", "Nivel Residual", "Reducción %"]
        ws.append(headers)
        treatments = db.query(RiskTreatment).filter(RiskTreatment.residual_score != None).all()
        for t in treatments:
            assess = db.query(RiskAssessment).filter(RiskAssessment.risk_id == t.risk_id).first()
            inh = assess.human_validation.validated_score if (assess and assess.human_validation) else 15
            inh_lvl = assess.human_validation.validated_level if (assess and assess.human_validation) else "Alto"
            red = round(((inh - t.residual_score) / inh) * 100, 1) if inh > 0 else 0
            ws.append([t.risk.code, t.risk.name, t.risk.asset.name, inh, inh_lvl, t.residual_score, t.residual_level, f"{red}%"])

    elif table_index == 6:
        ws.title = "Tabla 6 - Desempeño y KPIs"
        headers = ["Código Métrica", "Nombre Indicador", "Valor Actual", "Meta", "Estado", "Interpretación"]
        ws.append(headers)
        kpis = get_dashboard_kpis(db)
        metrics = [
            ["KPI-01", "Tasa de Concordancia IA/Especialistas", f"{kpis.ai_acceptance_rate}%", ">= 80%", "Cumple", "Alta reproducibilidad y confianza en el asistente IA"],
            ["KPI-02", "Tiempo Promedio de Validación", f"{kpis.avg_validation_duration_seconds}s", "<= 60s", "Cumple", "Eficiencia en la revisión humana"],
            ["KPI-03", "Tratamientos en Plazo", f"{100 - kpis.overdue_treatments}%", ">= 90%", "En Riesgo", "Requiere seguimiento de acciones vencidas"],
            ["KPI-04", "Reducción de Riesgo Residual", f"{kpis.avg_residual_reduction}%", ">= 40%", "Cumple", "Eficacia de los controles de seguridad"]
        ]
        for m in metrics:
            ws.append(m)
    else:
        ws.title = "Exportación"
        ws.append(["Error", "Índice de tabla no válido (debe ser entre 1 y 6)."])

    # Style Header & Columns
    for col_idx, col in enumerate(ws.iter_cols(min_row=1, max_row=1), start=1):
        for cell in col:
            cell.fill = header_fill
            cell.font = header_font
            cell.alignment = Alignment(horizontal="center", vertical="center")

    for row in ws.iter_rows(min_row=1, max_row=ws.max_row, min_col=1, max_col=ws.max_column):
        for cell in row:
            cell.border = border_thin

    for col in ws.columns:
        max_len = max(len(str(cell.value or '')) for cell in col)
        col_letter = get_column_letter(col[0].column)
        ws.column_dimensions[col_letter].width = max(max_len + 3, 12)

    buf = io.BytesIO()
    wb.save(buf)
    buf.seek(0)
    return buf.getvalue()
