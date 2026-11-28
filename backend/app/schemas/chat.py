from datetime import datetime, timezone

from pydantic import BaseModel, Field, field_validator

from app.models.conversation import Conversation, Message

MAX_MESSAGE_CHARS = 4000


def _iso(dt: datetime) -> str:
    # SQLite drops timezone info, so treat naive values as UTC and always send "Z".
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")


class MessageOut(BaseModel):
    id: str
    role: str  # "user" or "ai" (the frontend's word for the assistant)
    text: str
    createdAt: str


class ConversationOut(BaseModel):
    id: str
    title: str
    updatedAt: str
    messages: list[MessageOut]


class ConversationResponse(BaseModel):
    conversation: ConversationOut


class ConversationListResponse(BaseModel):
    conversations: list[ConversationOut]


class SuccessResponse(BaseModel):
    success: bool = True


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=MAX_MESSAGE_CHARS)
    conversation_id: str | None = None

    @field_validator("message")
    @classmethod
    def _not_blank(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("Please write something first.")
        return v


class EmotionDisplay(BaseModel):
    label: str
    confidence: float
    detected: list[dict] = Field(default_factory=list)
    top3: list[dict] = Field(default_factory=list)
    low_confidence: bool = False
    distress_level: str = "low"
    risk_flags: list[str] = Field(default_factory=list)


class ChatRiskSummary(BaseModel):
    risk_level: str
    elevated: bool
    risk_flags: list[str] = Field(default_factory=list)
    high_distress_emotions: list[str] = Field(default_factory=list)
    moderate_distress_emotions: list[str] = Field(default_factory=list)
    distress_score: float = 0.0
    is_diagnostic: bool = False


class ChatResponse(BaseModel):
    response: str
    conversation_id: str
    emotion: EmotionDisplay | None = None
    risk: ChatRiskSummary | None = None


def message_to_out(m: Message) -> MessageOut:
    return MessageOut(
        id=m.id,
        role="ai" if m.role == "assistant" else "user",
        text=m.content,
        createdAt=_iso(m.created_at),
    )


def conversation_to_out(c: Conversation) -> ConversationOut:
    return ConversationOut(
        id=c.id,
        title=c.title,
        updatedAt=_iso(c.updated_at),
        messages=[message_to_out(m) for m in c.messages],
    )
