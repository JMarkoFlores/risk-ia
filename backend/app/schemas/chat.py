"""Pydantic schemas for the RiskIA AI Chatbot endpoint."""
from typing import List, Literal, Optional
from pydantic import BaseModel, Field


class ChatHistoryItem(BaseModel):
    role: Literal["user", "assistant"]
    content: str


class ChatAction(BaseModel):
    type: Literal["set_theme", "set_language"]
    value: str


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=4000)
    history: List[ChatHistoryItem] = Field(default_factory=list)
    current_theme: Literal["dark", "light"] = "dark"
    current_language: Literal["es", "en"] = "es"


class ChatResponse(BaseModel):
    reply: str
    actions: List[ChatAction] = Field(default_factory=list)
    provider: str
    model: str
    groq_configured: bool


class ChatStatusResponse(BaseModel):
    groq_configured: bool
    groq_model: str
