
"""Database operations for conversations. Every lookup is filtered by user_id."""

import logging
from datetime import timedelta

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from app.models.conversation import Conversation, Message
from app.models.emotion_log import EmotionLog
from app.models.message_analysis import MessageAnalysis
from app.models.user import _now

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
    message_analysis_data: dict | None = None,
) -> Conversation:
    """Save chat first, then save emotion and risk history."""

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

    # Commit the actual conversation first.
    db.commit()

    if not emotion_log_data and not message_analysis_data:
        logger.warning(
            "No emotion or message analysis data received for message %s",
            user_message.id,
        )
        return conversation

    try:
        model_name = (
            (message_analysis_data or {}).get("model_name")
            or (emotion_log_data or {}).get("model_name")
            or "emotion_model_25"
        )

        if emotion_log_data:
            db.add(
                EmotionLog(
                    user_id=user_id,
                    message_id=user_message.id,
                    source_type="chat",
                    source_id=user_message.id,
                    emotion=emotion_log_data["emotion"],
                    confidence=float(emotion_log_data["confidence"]),
                    model_name=model_name,
                )
            )

        if message_analysis_data:
            db.add(
                MessageAnalysis(
                    message_id=user_message.id,
                    source_type="chat",
                    source_id=user_message.id,
                    detected_emotions=message_analysis_data.get(
                        "detected_emotions", []
                    ),
                    risk_level=message_analysis_data.get(
                        "risk_level", "unavailable"
                    ),
                    elevated=message_analysis_data.get("elevated", False),
                    risk_flags=message_analysis_data.get("risk_flags", []),
                    distress_score=float(
                        message_analysis_data.get("distress_score", 0.0)
                    ),
                    model_name=model_name,
                )
            )

        db.commit()

        logger.info(
            "Saved emotion and message analysis for chat message %s",
            user_message.id,
        )

    except IntegrityError:
        db.rollback()
        logger.exception(
            "Duplicate or integrity error saving analysis for message %s",
            user_message.id,
        )

    except Exception:
        db.rollback()
        logger.exception(
            "Failed to save analysis history for message %s",
            user_message.id,
        )

    return conversation


def get_message_analyses(
    db: Session,
    conversation: Conversation,
) -> dict[str, dict]:
    """Retrieve stored emotion and risk analysis for conversation messages."""

    message_ids = [
        message.id
        for message in conversation.messages
        if message.role == "user"
    ]

    if not message_ids:
        return {}

    emotion_stmt = select(EmotionLog).where(
        EmotionLog.source_type == "chat",
        EmotionLog.message_id.in_(message_ids),
    )
    emotion_records = db.scalars(emotion_stmt).all()

    analysis_stmt = select(MessageAnalysis).where(
        MessageAnalysis.source_type == "chat",
        MessageAnalysis.message_id.in_(message_ids),
    )
    analysis_records = db.scalars(analysis_stmt).all()

    emotions_by_message = {
        record.message_id: record
        for record in emotion_records
        if record.message_id
    }

    analyses_by_message = {
        record.message_id: record
        for record in analysis_records
        if record.message_id
    }

    result = {}

    for message_id in message_ids:
        emotion_record = emotions_by_message.get(message_id)

        if not emotion_record:
            continue

        analysis_record = analyses_by_message.get(message_id)

        detected_emotions = (
            analysis_record.detected_emotions
            if analysis_record else []
        )

        risk_flags = (
            analysis_record.risk_flags
            if analysis_record else []
        )

        high_distress = [
            flag.split(":", 1)[1]
            for flag in risk_flags
            if flag.startswith("high_distress_emotion:")
        ]

        moderate_distress = [
            flag.split(":", 1)[1]
            for flag in risk_flags
            if flag.startswith("moderate_distress_emotion:")
        ]

        result[message_id] = {
            "label": emotion_record.emotion,
            "confidence": float(emotion_record.confidence),
            "detected_emotions": detected_emotions,
            "risk": {
                "risk_level": (
                    analysis_record.risk_level
                    if analysis_record else "unavailable"
                ),
                "elevated": (
                    analysis_record.elevated
                    if analysis_record else False
                ),
                "risk_flags": risk_flags,
                "high_distress_emotions": high_distress,
                "moderate_distress_emotions": moderate_distress,
                "distress_score": (
                    float(analysis_record.distress_score)
                    if analysis_record else 0.0
                ),
                "is_diagnostic": False,
            },
        }

    return result
