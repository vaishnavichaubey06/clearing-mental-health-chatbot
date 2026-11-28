
"""Database operations for conversations. Every lookup is filtered by user_id."""

import logging
from datetime import timedelta

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from app.models.conversation import Conversation, Message
from app.models.emotion_log import EmotionLog
from app.models.user import _now
from app.services.emotion_service import EMOTION_MODEL_NAME

logger = logging.getLogger(__name__)

DEFAULT_TITLE = "New conversation"
LIST_LIMIT = 100


def list_for_user(db: Session, user_id: str) -> list[Conversation]:
    stmt = (
        select(Conversation)
        .where(Conversation.user_id == user_id)
        .options(selectinload(Conversation.messages))
        .order_by(Conversation.updated_at.desc())
        .limit(LIST_LIMIT)
    )
    return list(db.scalars(stmt))


def get_owned(
    db: Session,
    user_id: str,
    conversation_id: str,
) -> Conversation | None:
    stmt = select(Conversation).where(
        Conversation.id == conversation_id,
        Conversation.user_id == user_id,
    )
    return db.scalar(stmt)


def create_empty(db: Session, user_id: str) -> Conversation:
    conversation = Conversation(user_id=user_id, title=DEFAULT_TITLE)
    db.add(conversation)
    db.commit()
    return conversation


def delete(db: Session, conversation: Conversation) -> None:
    db.delete(conversation)
    db.commit()


def make_title(text: str) -> str:
    return " ".join(text.split())[:48] or DEFAULT_TITLE


def save_exchange(
    db: Session,
    user_id: str,
    conversation: Conversation | None,
    user_text: str,
    reply_text: str,
    emotion_log_data: dict | None = None,
) -> Conversation:
    """
    Save the user message and assistant reply first.

    Emotion history is saved separately as a best-effort operation.
    An emotion logging failure must never undo a successful chat exchange.
    """

    if conversation is None:
        conversation = Conversation(
            user_id=user_id,
            title=make_title(user_text),
        )
        db.add(conversation)

    elif conversation.title == DEFAULT_TITLE and not conversation.messages:
        conversation.title = make_title(user_text)

    now = _now()

    user_message = Message(
        role="user",
        content=user_text,
        created_at=now,
    )

    assistant_message = Message(
        role="assistant",
        content=reply_text,
        created_at=now + timedelta(milliseconds=1),
    )

    conversation.messages.append(user_message)
    conversation.messages.append(assistant_message)
    conversation.updated_at = now

    # Commit chat messages before attempting emotion logging.
    db.commit()

    if emotion_log_data:
        try:
            model_name = emotion_log_data.get(
                "model_name",
                EMOTION_MODEL_NAME,
            )

            emotion_log = EmotionLog(
                user_id=user_id,
                message_id=user_message.id,
                source_type="chat",
                source_id=user_message.id,
                emotion=emotion_log_data["emotion"],
                confidence=float(emotion_log_data["confidence"]),
                model_name=model_name,
            )

            db.add(emotion_log)
            db.commit()

        except IntegrityError:
            db.rollback()
            logger.info(
                "Emotion record already exists for chat message %s",
                user_message.id,
            )

        except Exception:
            db.rollback()
            logger.exception(
                "Could not save emotion history for user %s",
                user_id,
            )

    return conversation
