
"""The chat flow: check ownership, score user emotion & distress, build bounded context, ask the LLM, save the exchange."""

from sqlalchemy.orm import Session

from app.ai.llm import LLMClient
from app.ai.prompts import SYSTEM_PROMPT
from app.models.conversation import Conversation, Message
from app.services import conversation_service
from app.services.emotion_service import (
    EMOTION_MODEL_NAME,
    VALID_EMOTIONS,
    analyze_emotion,
)
from app.services.risk_analysis_service import assess_emotion_distress


class ConversationNotFound(Exception):
    pass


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
) -> tuple[Conversation, str, dict | None, dict | None]:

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
    risk_summary = None

    # Score every incoming user message with V4_25_Emotion_Model so both
    # emotion display (when enabled) and distress/risk escalation run reliably.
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
            risk_summary = assess_emotion_distress(emotion_result)

            # Provide the tentative emotion estimate to the LLM when
            # chatbot emotion detection is enabled and confidence is strong
            # (or an emotion cleared its calibrated threshold).
            detected_labels = emotion_result.get("detected") or []
            low_confidence = bool(emotion_result.get("low_confidence", False))

            if show_emotion and (
                confidence >= 0.70 or (detected_labels and not low_confidence)
            ):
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

            # Inject gentle supportive escalation guidance when high-distress
            # emotions trigger elevated risk flags.
            if risk_summary.get("elevated"):
                distress_labels = ", ".join(
                    risk_summary.get("high_distress_emotions")
                    or [emotion]
                )
                messages.append({
                    "role": "system",
                    "content": (
                        "Distress-escalation signal detected in the latest "
                        f"user message ({distress_labels}; risk_level="
                        f"{risk_summary['risk_level']}). Respond with extra "
                        "warmth, validation, and calm grounding. If the user "
                        "seems overwhelmed or unsafe, gently mention reaching "
                        "out to a trusted person, counselor, or crisis "
                        "support line, without diagnosing or assuming crisis."
                    ),
                })

            # Display emotion only when the chat setting is enabled.
            if show_emotion:
                emotion_display = {
                    "label": emotion,
                    "confidence": round(float(confidence), 4),
                    "detected": detected_labels,
                    "top3": emotion_result.get("top3", []),
                    "low_confidence": low_confidence,
                    "distress_level": risk_summary["risk_level"],
                    "risk_flags": risk_summary["risk_flags"],
                }

            # Save a historical prediction when either the user enabled
            # chat emotion detection or consented to wellbeing analysis.
            if show_emotion or analyze_for_wellbeing:
                emotion_log_data = {
                    "emotion": emotion,
                    "confidence": float(confidence),
                    "model_name": emotion_result.get(
                        "model",
                        EMOTION_MODEL_NAME,
                    ),
                }

    except Exception:
        # Emotion analysis must never break normal chatbot operation.
        emotion_result = None
        emotion_display = None
        emotion_log_data = None
        risk_summary = None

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

    return conversation, reply, emotion_display, risk_summary
