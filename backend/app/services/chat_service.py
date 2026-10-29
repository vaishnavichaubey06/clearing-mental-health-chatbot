"""The chat flow: check ownership, build bounded context, ask the LLM, save the exchange."""

from sqlalchemy.orm import Session
from app.ai.llm import LLMClient
from app.ai.prompts import SYSTEM_PROMPT
from app.models.conversation import Conversation, Message
from app.services import conversation_service
from app.services.emotion_service import analyze_emotion


class ConversationNotFound(Exception):
    pass


def build_llm_messages(history: list[Message], new_text: str, limit: int) -> list[dict]:
    past = [{"role": m.role, "content": m.content} for m in history][-limit:]
    while past and past[0]["role"] != "user":  # start the history on a user turn
        past.pop(0)
    return [{"role": "system", "content": SYSTEM_PROMPT}, *past, {"role": "user", "content": new_text}]



def send_message(
    db: Session,
    user_id: str,
    text: str,
    conversation_id: str | None,
    llm: LLMClient,
    history_limit: int,
) -> tuple[Conversation, str]:
    conversation = None

    if conversation_id:
        # Never trust a client-supplied ID: it must belong to this user.
        conversation = conversation_service.get_owned(db, user_id, conversation_id)
        if conversation is None:
            raise ConversationNotFound

    messages = build_llm_messages(
        conversation.messages if conversation else [],
        text,
        history_limit,
    )

    # Emotion is optional context. If analysis fails, normal chat still works.
    try:
        emotion_result = analyze_emotion(text)
        
        emotion = emotion_result.get("emotion")
        confidence = emotion_result.get("confidence")

        if (
            isinstance(emotion, str)
            and emotion in {"sadness", "joy", "love", "anger", "fear", "surprise"}
            and isinstance(confidence, (int, float))
            and 0.0 <= confidence <= 1.0
            and confidence >= 0.70
        ):
                       
                       messages.append({
                "role": "system",
                "content": (
                    "Optional emotion-model estimate for the latest user message: "
                    f"{emotion} (confidence {confidence:.0%}). This estimate may be "
                    "wrong. Treat it only as a tentative clue; prioritize the user's "
                    "actual words and conversation history. Do not tell the user that "
                    "they feel this emotion as a fact, and do not use this estimate "
                    "for diagnosis or risk assessment."
                ),
            })
                       print("EMOTION CONTEXT ADDED:", len(messages) > 0)
    except Exception:
        # Never let optional emotion analysis break the existing chat flow.
        pass
   

    reply = llm.reply(messages)
    conversation = conversation_service.save_exchange(
        db, user_id, conversation, text, reply
    )
    return conversation, reply
