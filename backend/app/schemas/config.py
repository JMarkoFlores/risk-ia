"""Configuration schemas."""
from datetime import datetime
from typing import Optional, List, Dict, Any
from pydantic import BaseModel


class CriticalityThresholdUpdate(BaseModel):
    min_score: int
    max_score: int
    color_hex: str
    description: Optional[str] = None


class CriticalityThresholdResponse(BaseModel):
    id: str
    level_name: str
    min_score: int
    max_score: int
    color_hex: str
    description: Optional[str] = None
    is_active: bool

    class Config:
        from_attributes = True


class PromptVersionResponse(BaseModel):
    id: str
    version: str
    name: str
    system_prompt: str
    user_prompt_template: str
    description: Optional[str] = None
    is_active: bool
    created_at: datetime

    class Config:
        from_attributes = True


class AIModelConfigResponse(BaseModel):
    id: str
    provider: str
    model_name: str
    temperature: int
    max_tokens: int
    is_default: bool
    created_at: datetime

    class Config:
        from_attributes = True
