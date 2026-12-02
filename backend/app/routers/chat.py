"""AI Chatbot API router (GroqCloud + Live DB Context + UI Commands)."""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db
from app.dependencies import get_current_user
from app.models.user import User
from app.schemas.chat import ChatRequest, ChatResponse, ChatStatusResponse
from app.services.chatbot_service import process_chat_message

router = APIRouter(prefix="/chat", tags=["Asistente IA (Chatbot)"])


@router.get("/status", response_model=ChatStatusResponse)
def get_chat_status(current_user: User = Depends(get_current_user)):
    """Indica si GroqCloud está configurado en el servidor."""
    groq_key = (settings.GROQ_API_KEY or "").strip()
    return ChatStatusResponse(
        groq_configured=len(groq_key) > 10,
        groq_model=settings.GROQ_MODEL,
    )


@router.post("", response_model=ChatResponse)
async def chat_with_assistant(
    payload: ChatRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Procesa consultas de texto o voz usando GroqCloud y contexto en vivo de PostgreSQL."""
    result = await process_chat_message(
        db=db,
        message=payload.message,
        history=[h.model_dump() for h in payload.history],
        current_theme=payload.current_theme,
        current_language=payload.current_language,
        username=current_user.full_name or current_user.username,
    )
    return ChatResponse(**result)
