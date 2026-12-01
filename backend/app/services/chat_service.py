
"""The chat flow: check ownership, build bounded context, ask the LLM, save the exchange."""

from sqlalchemy.orm import Session

from app.ai.llm import LLMClient
from app.ai.prompts import SYSTEM_PROMPT
from app.models.conversation import Conversation, Message
from app.services import conversation_service
from app.services.emotion_service import analyze_emotion
from app.services.risk_analysis_service import assess_emotion_distress


class ConversationNotFound(Exception):
    pass


VALID_EMOTIONS = {
    "admiration", "amusement", "anger", "annoyance", "approval",
    "caring", "confusion", "curiosity", "desire", "disappointment",
    "disapproval", "disgust", "embarrassment", "excitement", "fear",
    "gratitude", "joy", "love", "nervousness", "neutral", "optimism",
    "realization", "remorse", "sadness", "surprise",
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
    message_analysis_data = None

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

                detected_emotions = emotion_result.get(
                    "detected_emotions", []
                )

                valid_detected_emotions = []

                if isinstance(detected_emotions, list):
                    for item in detected_emotions:
                        if not isinstance(item, dict):
                            continue

                        label = item.get("emotion")
                        probability = item.get("probability")

                        if (
                            isinstance(label, str)
                            and label in VALID_EMOTIONS
                            and isinstance(probability, (int, float))
                            and 0.0 <= probability <= 1.0
                        ):
                            valid_detected_emotions.append({
                                "label": label,
                                "confidence": round(
                                    float(probability), 4
                                ),
                            })

                if not valid_detected_emotions:
                    valid_detected_emotions = [{
                        "label": emotion,
                        "confidence": round(float(confidence), 4),
                    }]

                risk_display = None

                try:
                    risk_input = {
                        "emotion": emotion_result["emotion"],
                        "confidence": emotion_result["confidence"],
                        "detected": emotion_result.get(
                            "detected_emotions", []
                        ),
                        "probabilities": emotion_result.get(
                            "probabilities", {}
                        ),
                        "low_confidence": emotion_result.get(
                            "low_confidence", True
                        ),
                    }

                    risk_result = assess_emotion_distress(risk_input)

                    if isinstance(risk_result, dict):
                        risk_display = risk_result

                except Exception:
                    risk_display = None

                if show_emotion:
                    emotion_display = {
                        "label": emotion,
                        "confidence": round(float(confidence), 4),
                        "detected_emotions": valid_detected_emotions,
                        "risk": risk_display,
                    }

                model_name = emotion_result.get(
                    "model",
                    "emotion_model_25",
                )

                emotion_log_data = {
                    "emotion": emotion,
                    "confidence": float(confidence),
                    "model_name": model_name,
                }

                # Prepare the additional analysis history.
                # Primary emotion and confidence remain in emotion_logs.
                message_analysis_data = {
                    "detected_emotions": valid_detected_emotions,
                    "risk_level": (
                        risk_display.get("risk_level", "unavailable")
                        if risk_display else "unavailable"
                    ),
                    "elevated": (
                        bool(risk_display.get("elevated", False))
                        if risk_display else False
                    ),
                    "risk_flags": (
                        risk_display.get("risk_flags", [])
                        if risk_display else []
                    ),
                    "distress_score": (
                        float(risk_display.get("distress_score", 0.0))
                        if risk_display else 0.0
                    ),
                    "model_name": model_name,
                }

        except Exception:
            emotion_result = None
            emotion_display = None
            emotion_log_data = None
            message_analysis_data = None

    # Generate the chatbot response.
    reply = llm.reply(messages)

    # Save conversation, emotion and analysis history.
    conversation = conversation_service.save_exchange(
        db=db,
        user_id=user_id,
        conversation=conversation,
        user_text=text,
        reply_text=reply,
        emotion_log_data=emotion_log_data,
        message_analysis_data=message_analysis_data,
    )

    return conversation, reply, emotion_display
