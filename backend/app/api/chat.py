
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.ai.llm import LLMClient, LLMError, get_llm_client
from app.api.deps import get_current_user
from app.core.config import get_settings
from app.db.session import get_db
from app.models.user import User
from app.schemas.chat import (
    ChatRequest,
    ChatResponse,
    ChatRiskSummary,
    EmotionDisplay,
)
from app.services.chat_service import ConversationNotFound, send_message

router = APIRouter(tags=["chat"])


@router.post("/chat", response_model=ChatResponse)
def chat(
    payload: ChatRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    llm: LLMClient = Depends(get_llm_client),
):
    try:
        conversation, reply, emotion, risk = send_message(
            db=db,
            user_id=user.id,
            text=payload.message,
            conversation_id=payload.conversation_id,
            llm=llm,
            history_limit=get_settings().chat_history_limit,
            show_emotion=user.emotion_detection_enabled,
            analyze_for_wellbeing=user.wellbeing_analysis_enabled,
        )

    except ConversationNotFound:
        raise HTTPException(404, "Conversation not found.")

    except LLMError as exc:
        raise HTTPException(exc.status_code, exc.public_message)

    return ChatResponse(
        response=reply,
        conversation_id=conversation.id,
        emotion=EmotionDisplay(**emotion) if emotion else None,
        risk=ChatRiskSummary(**risk) if risk else None,
    )
