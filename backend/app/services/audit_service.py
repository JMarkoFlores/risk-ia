"""Audit service for logging critical security and operational events."""
import logging
from typing import Optional, Dict, Any
from sqlalchemy.orm import Session
from app.models.audit import AuditLog

logger = logging.getLogger(__name__)


def record_audit_log(
    db: Session,
    module: str,
    action: str,
    username: str = "ANONYMOUS",
    user_id: Optional[str] = None,
    role_name: Optional[str] = None,
    entity_name: Optional[str] = None,
    entity_id: Optional[str] = None,
    ip_address: Optional[str] = None,
    session_id: Optional[str] = None,
    operation_result: str = "SUCCESS",
    details: Optional[Dict[str, Any]] = None
) -> AuditLog:
    """Persist an immutable audit log entry to PostgreSQL."""
    try:
        log_entry = AuditLog(
            module=module,
            action=action,
            username=username,
            user_id=user_id,
            role_name=role_name,
            entity_name=entity_name,
            entity_id=entity_id,
            ip_address=ip_address,
            session_id=session_id,
            operation_result=operation_result,
            details_json=details or {}
        )
        db.add(log_entry)
        db.commit()
        db.refresh(log_entry)
        return log_entry
    except Exception as e:
        logger.error(f"Failed to record audit log: {str(e)}")
        db.rollback()
        return None
