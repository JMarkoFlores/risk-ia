"""Audit Trail API router (Module 14)."""
from typing import List, Optional
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, Query, Response
from sqlalchemy.orm import Session
from sqlalchemy import desc
import io
import openpyxl

from app.database import get_db
from app.models.audit import AuditLog
from app.models.user import User
from app.schemas.audit import AuditLogResponse
from app.dependencies import require_role

router = APIRouter(prefix="/audit", tags=["Bitácora de Auditoría"])


@router.get("/logs", response_model=List[AuditLogResponse])
def get_audit_logs(
    module: Optional[str] = None,
    action: Optional[str] = None,
    username: Optional[str] = None,
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=500),
    db: Session = Depends(get_db),
    auditor: User = Depends(require_role(["Administrador", "Auditor"]))
):
    """
    Module 14: Centralized audit log query.
    Restricted to Administrator and Auditor roles.
    """
    query = db.query(AuditLog)
    if module:
        query = query.filter(AuditLog.module == module)
    if action:
        query = query.filter(AuditLog.action == action)
    if username:
        query = query.filter(AuditLog.username == username)

    logs = query.order_by(desc(AuditLog.timestamp)).offset(skip).limit(limit).all()
    return [AuditLogResponse.model_validate(l) for l in logs]


@router.get("/export")
def export_audit_logs(
    db: Session = Depends(get_db),
    auditor: User = Depends(require_role(["Administrador", "Auditor"]))
):
    """Export complete audit trail to Excel."""
    logs = db.query(AuditLog).order_by(desc(AuditLog.timestamp)).limit(1000).all()
    
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Bitácora de Auditoría"
    ws.append(["Timestamp UTC", "Usuario", "Rol", "Módulo", "Acción", "Entidad", "ID Entidad", "Resultado", "IP", "Sesión"])
    
    for l in logs:
        ws.append([
            l.timestamp.strftime("%Y-%m-%d %H:%M:%S"),
            l.username,
            l.role_name or "",
            l.module,
            l.action,
            l.entity_name or "",
            l.entity_id or "",
            l.operation_result,
            l.ip_address or "",
            l.session_id or ""
        ])

    buf = io.BytesIO()
    wb.save(buf)
    buf.seek(0)
    
    filename = f"Bitacora_Auditoria_{datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')}.xlsx"
    return Response(
        content=buf.getvalue(),
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f"attachment; filename={filename}"}
    )
