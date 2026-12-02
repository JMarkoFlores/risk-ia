"""Reports and High-Resolution Scientific Chart Export API router (Modules 10 & 13)."""
from typing import Optional
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, Query, Response, Request
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
import io

from app.database import get_db
from app.models.user import User
from app.models.configuration import ReportHistory
from app.dependencies import get_current_user, get_client_ip
from app.services.report_service import (
    generate_executive_pdf_report,
    generate_executive_word_report,
    generate_excel_export_table
)
from app.services.chart_export_service import export_chart_by_index
from app.services.audit_service import record_audit_log

router = APIRouter(prefix="/reports", tags=["Reportes y Exportaciones Científicas"])


@router.get("/pdf")
def download_pdf_report(
    department: Optional[str] = None,
    request: Request = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Module 13: Generate and download Executive PDF Report with cover, KPIs and tables."""
    pdf_bytes = generate_executive_pdf_report(db, generated_by=current_user.full_name, department=department)
    
    # Record report generation history
    filename = f"Informe_Ejecutivo_Riesgos_{datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')}.pdf"
    history = ReportHistory(
        report_type="Executive_Risk_Report",
        format="PDF",
        filename=filename,
        filepath="in-memory",
        generated_by=current_user.username,
        filters_applied={"department": department}
    )
    db.add(history)
    db.commit()

    record_audit_log(
        db, module="Reportes", action="GENERATE_REPORT_PDF",
        username=current_user.username, user_id=current_user.id,
        ip_address=get_client_ip(request), details={"filename": filename}
    )

    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f"attachment; filename={filename}"}
    )


@router.get("/word")
def download_word_report(
    department: Optional[str] = None,
    request: Request = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Module 13: Generate and download editable Word (.docx) report."""
    docx_bytes = generate_executive_word_report(db, generated_by=current_user.full_name, department=department)
    filename = f"Informe_Gerencial_Riesgos_{datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')}.docx"

    record_audit_log(
        db, module="Reportes", action="GENERATE_REPORT_DOCX",
        username=current_user.username, user_id=current_user.id,
        ip_address=get_client_ip(request), details={"filename": filename}
    )

    return Response(
        content=docx_bytes,
        media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        headers={"Content-Disposition": f"attachment; filename={filename}"}
    )


@router.get("/excel/{table_index}")
def download_excel_table(
    table_index: int,
    request: Request = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Module 11 & 13: Export any of the 6 Analytical Tables to styled Excel format.
    Respects filters and exports the entirety of registered data.
    """
    if table_index < 1 or table_index > 6:
        raise HTTPException(status_code=400, detail="Índice de tabla inválido. Debe ser entre 1 y 6.")

    excel_bytes = generate_excel_export_table(table_index, db)
    filename = f"Tabla_{table_index}_Analitica_{datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')}.xlsx"

    record_audit_log(
        db, module="Reportes", action=f"EXPORT_EXCEL_TABLE_{table_index}",
        username=current_user.username, user_id=current_user.id,
        ip_address=get_client_ip(request), details={"table_index": table_index, "filename": filename}
    )

    return Response(
        content=excel_bytes,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f"attachment; filename={filename}"}
    )


@router.get("/charts/{figure_index}")
def download_scientific_chart(
    figure_index: int,
    format: str = Query("png", description="Format: png, svg, pdf"),
    dpi: int = Query(600, ge=300, le=1200, description="DPI resolution for PNG (min 600 dpi for academic papers)"),
    request: Request = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Module 10: Export any of the 6 scientific figures at publication grade resolution.
    PNG is generated with minimum 600 DPI real physical resolution and metadata.
    Also supports vector SVG and vector PDF.
    """
    try:
        chart_bytes = export_chart_by_index(db, figure_index, output_format=format, dpi=dpi)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    ext = format.lower()
    media_types = {
        "png": "image/png",
        "svg": "image/svg+xml",
        "pdf": "application/pdf"
    }
    filename = f"Figura_{figure_index}_Cientifica_{dpi}dpi.{ext}"

    record_audit_log(
        db, module="Reportes", action=f"EXPORT_CHART_FIGURE_{figure_index}",
        username=current_user.username, user_id=current_user.id,
        ip_address=get_client_ip(request), details={"figure_index": figure_index, "format": ext, "dpi": dpi}
    )

    return Response(
        content=chart_bytes,
        media_type=media_types.get(ext, "image/png"),
        headers={"Content-Disposition": f"attachment; filename={filename}"}
    )
