"""Asset Pydantic schemas."""
from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field


class AssetBase(BaseModel):
    code: str = Field(..., max_length=50)
    name: str = Field(..., max_length=150)
    description: Optional[str] = None
    category: str = Field(..., max_length=100)
    owner: str = Field(..., max_length=150)
    department: str = Field(..., max_length=100)
    location: str = Field(..., max_length=150)
    classification: str = Field(default="Confidencial")
    confidentiality: int = Field(ge=1, le=5, default=3)
    integrity: int = Field(ge=1, le=5, default=3)
    availability: int = Field(ge=1, le=5, default=3)
    status: str = Field(default="Activo")


class AssetCreate(AssetBase):
    pass


class AssetUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    category: Optional[str] = None
    owner: Optional[str] = None
    department: Optional[str] = None
    location: Optional[str] = None
    classification: Optional[str] = None
    confidentiality: Optional[int] = Field(None, ge=1, le=5)
    integrity: Optional[int] = Field(None, ge=1, le=5)
    availability: Optional[int] = Field(None, ge=1, le=5)
    status: Optional[str] = None


class AssetResponse(AssetBase):
    id: str
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True
