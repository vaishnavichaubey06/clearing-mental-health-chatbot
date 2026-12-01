from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models.user import User
from app.schemas.chat import (
    ConversationListResponse,
    ConversationResponse,
    SuccessResponse,
    conversation_to_out,
)
from app.services import conversation_service as svc

router = APIRouter(tags=["conversations"])


def _owned_or_404(db: Session, user: User, conversation_id: str):
    conversation = svc.get_owned(db, user.id, conversation_id)
    if conversation is None:  # 404, not 403, so IDs of other users' chats are not revealed
        raise HTTPException(404, "Conversation not found.")
    return conversation



@router.get("/conversations", response_model=ConversationListResponse)
def list_conversations(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    conversations = []

    for conversation in svc.list_for_user(db, user.id):
        analyses = svc.get_message_analyses(db, conversation)

        conversations.append(
            conversation_to_out(conversation, analyses)
        )

    return ConversationListResponse(conversations=conversations)



@router.post("/conversations", response_model=ConversationResponse, status_code=201)
def create_conversation(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return ConversationResponse(conversation=conversation_to_out(svc.create_empty(db, user.id)))



@router.get("/conversations/{conversation_id}", response_model=ConversationResponse)
def get_conversation(
    conversation_id: str,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    conversation = _owned_or_404(db, user, conversation_id)

    analyses = svc.get_message_analyses(db, conversation)

    return ConversationResponse(
        conversation=conversation_to_out(conversation, analyses)
    )



@router.delete("/conversations/{conversation_id}", response_model=SuccessResponse)
def delete_conversation(
    conversation_id: str, db: Session = Depends(get_db), user: User = Depends(get_current_user)
):
    svc.delete(db, _owned_or_404(db, user, conversation_id))
    return SuccessResponse()
