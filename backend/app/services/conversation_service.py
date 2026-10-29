"""Database operations for conversations. Every lookup is filtered by user_id, which is
what stops one user from reading or changing another user's conversations."""

from datetime import timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.models.conversation import Conversation, Message
from app.models.user import _now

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


def get_owned(db: Session, user_id: str, conversation_id: str) -> Conversation | None:
    stmt = select(Conversation).where(
        Conversation.id == conversation_id, Conversation.user_id == user_id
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
) -> Conversation:
    """Save the user's message and the reply in ONE commit, creating the conversation if
    needed. Because it is one commit, a failure never leaves half an exchange behind."""
    if conversation is None:
        conversation = Conversation(user_id=user_id, title=make_title(user_text))
        db.add(conversation)
    elif conversation.title == DEFAULT_TITLE and not conversation.messages:
        conversation.title = make_title(user_text)

    now = _now()
    # Explicit, distinct timestamps keep the order stable even on coarse clocks.
    conversation.messages.append(Message(role="user", content=user_text, created_at=now))
    conversation.messages.append(
        Message(role="assistant", content=reply_text, created_at=now + timedelta(milliseconds=1))
    )
    conversation.updated_at = now
    db.commit()
    return conversation
