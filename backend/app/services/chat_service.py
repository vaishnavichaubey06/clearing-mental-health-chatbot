
"""The chat flow: check ownership, build bounded context, ask the LLM, save the exchange."""

from sqlalchemy.orm import Session

from app.ai.llm import LLMClient
from app.ai.prompts import SYSTEM_PROMPT
from app.models.conversation import Conversation, Message
from app.services import conversation_service
from app.services.emotion_service import analyze_emotion


class ConversationNotFound(Exception):
    pass


VALID_EMOTIONS = {
    "sadness",
    "joy",
    "love",
    "anger",
    "fear",
    "surprise",
}


def build_llm_messages(
    history: list[Message],
    new_text: str,
    limit: int,
) -> list[dict]:
    past = [
        {"role": message.role, "content": message.content}
        for message in history
    ][-limit:]

    while past and past[0]["role"] != "user":
        past.pop(0)

    return [
        {"role": "system", "content": SYSTEM_PROMPT},
        *past,
        {"role": "user", "content": new_text},
    ]


def send_message(
    db: Session,
    user_id: str,
    text: str,
    conversation_id: str | None,
    llm: LLMClient,
    history_limit: int,
    show_emotion: bool = True,
    analyze_for_wellbeing: bool = False,
) -> tuple[Conversation, str, dict | None]:

    conversation = None

    if conversation_id:
        conversation = conversation_service.get_owned(
            db,
            user_id,
            conversation_id,
        )

        if conversation is None:
            raise ConversationNotFound

    messages = build_llm_messages(
        conversation.messages if conversation else [],
        text,
        history_limit,
    )

    emotion_result = None
    emotion_display = None
    emotion_log_data = None

    # Run the emotion model only when at least one relevant
    # user preference permits this processing.
    should_analyze_emotion = (
        show_emotion or analyze_for_wellbeing
    )

    if should_analyze_emotion:
        try:
            emotion_result = analyze_emotion(text)

            emotion = emotion_result.get("emotion")
            confidence = emotion_result.get("confidence")

            valid_emotion = (
                isinstance(emotion, str)
                and emotion in VALID_EMOTIONS
                and isinstance(confidence, (int, float))
                and 0.0 <= confidence <= 1.0
            )

            if valid_emotion:

                # Only provide the emotion hint to the LLM
                # when chatbot emotion detection is enabled.
                if show_emotion and confidence >= 0.70:
                    messages.append({
                        "role": "system",
                        "content": (
                            "Optional emotion-model estimate for the latest "
                            f"user message: {emotion} "
                            f"(confidence {confidence:.0%}). This estimate "
                            "may be wrong. Treat it only as a tentative "
                            "clue; prioritize the user's actual words and "
                            "conversation history. Do not tell the user "
                            "that they feel this emotion as a fact, and "
                            "do not use this estimate for diagnosis."
                        ),
                    })

                # Display emotion only when the chat setting is enabled.
                if show_emotion:
                    emotion_display = {
                        "label": emotion,
                        "confidence": round(float(confidence), 4),
                    }

                # Save a historical prediction when either the user
                # enabled chat emotion detection or explicitly consented
                # to background wellbeing analysis.
                emotion_log_data = {
                    "emotion": emotion,
                    "confidence": float(confidence),
                    "model_name": emotion_result.get(
                        "model",
                        "emotion_model_v2",
                    ),
                }

        except Exception:
            # Emotion analysis must never break normal chatbot operation.
            emotion_result = None
            emotion_display = None
            emotion_log_data = None

    # Generate the chatbot response.
    reply = llm.reply(messages)

    # Save the conversation and, separately, its emotion history.
    conversation = conversation_service.save_exchange(
        db=db,
        user_id=user_id,
        conversation=conversation,
        user_text=text,
        reply_text=reply,
        emotion_log_data=emotion_log_data,
    )

    return conversation, reply, emotion_display
