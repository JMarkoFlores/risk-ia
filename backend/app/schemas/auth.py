"""Authentication and User schemas."""
from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, Field


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int
    user: "UserResponse"


class TokenPayload(BaseModel):
    sub: str
    username: str
    roles: List[str] = []
    permissions: List[str] = []
    jti: Optional[str] = None


class LoginRequest(BaseModel):
    username: str
    password: str


class PasswordChangeRequest(BaseModel):
    current_password: str
    new_password: str = Field(..., min_length=8)


class PermissionResponse(BaseModel):
    id: str
    code: str
    name: str
    description: Optional[str] = None
    module: str

    class Config:
        from_attributes = True


class RoleResponse(BaseModel):
    id: str
    name: str
    description: Optional[str] = None
    is_system: bool
    permissions: List[PermissionResponse] = []

    class Config:
        from_attributes = True


class UserCreate(BaseModel):
    username: str = Field(..., min_length=3, max_length=50)
    email: str = Field(..., max_length=255)
    full_name: str
    password: str = Field(..., min_length=8)
    department: Optional[str] = None
    position: Optional[str] = None
    role_names: List[str] = ["Analista de ciberseguridad"]


class UserUpdate(BaseModel):
    email: Optional[str] = None
    full_name: Optional[str] = None
    department: Optional[str] = None
    position: Optional[str] = None
    is_active: Optional[bool] = None
    role_names: Optional[List[str]] = None


class UserResponse(BaseModel):
    id: str
    username: str
    email: str
    full_name: str
    department: Optional[str] = None
    position: Optional[str] = None
    is_active: bool
    is_superuser: bool
    roles: List[RoleResponse] = []
    created_at: datetime

    class Config:
        from_attributes = True


class SessionResponse(BaseModel):
    id: str
    ip_address: Optional[str] = None
    user_agent: Optional[str] = None
    active_module: Optional[str] = None
    last_heartbeat: datetime
    expires_at: datetime
    is_revoked: bool

    class Config:
        from_attributes = True


class HeartbeatRequest(BaseModel):
    module: str
