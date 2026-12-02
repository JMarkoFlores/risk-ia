"""Audit schemas."""
from datetime import datetime
from typing import Optional, Any, Dict
from pydantic import BaseModel


class AuditLogResponse(BaseModel):
    id: str
    timestamp: datetime
    user_id: Optional[str] = None
    username: str
    role_name: Optional[str] = None
    module: str
    action: str
    entity_name: Optional[str] = None
    entity_id: Optional[str] = None
    ip_address: Optional[str] = None
    session_id: Optional[str] = None
    operation_result: str
    details_json: Optional[Dict[str, Any]] = None

    class Config:
        from_attributes = True


class AuditLogFilter(BaseModel):
    module: Optional[str] = None
    action: Optional[str] = None
    username: Optional[str] = None
    operation_result: Optional[str] = None
    start_date: Optional[datetime] = None
    end_date: Optional[datetime] = None
    skip: int = 0
    limit: int = 100
