"""Audit trail database model."""
import uuid
from datetime import datetime, timezone
from sqlalchemy import Column, String, Text, DateTime, ForeignKey, JSON
from app.database import Base


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    timestamp = Column(DateTime, default=lambda: datetime.now(timezone.utc), index=True)
    
    user_id = Column(String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    username = Column(String(100), nullable=False, default="ANONYMOUS", index=True)
    role_name = Column(String(50), nullable=True)
    
    module = Column(String(50), nullable=False, index=True)
    action = Column(String(100), nullable=False, index=True)
    entity_name = Column(String(100), nullable=True, index=True)
    entity_id = Column(String(100), nullable=True, index=True)
    
    ip_address = Column(String(45), nullable=True)
    session_id = Column(String(100), nullable=True, index=True)
    operation_result = Column(String(20), default="SUCCESS")  # SUCCESS, FAILURE, BLOCKED
    
    details_json = Column(JSON, nullable=True)
