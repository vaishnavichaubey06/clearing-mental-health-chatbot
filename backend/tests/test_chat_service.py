
from unittest.mock import Mock

from app.services import chat_service


def test_confident_emotion_is_added_to_llm_context(db, monkeypatch):
    """A confident emotion prediction should be passed to the LLM."""
    monkeypatch.setattr(
        chat_service,
        "analyze_emotion",
        lambda text: {
            "emotion": "fear",
            "confidence": 0.95,
            "model": "emotion_model_v2",
            "is_diagnostic": False,
        },
    )

    llm = Mock()
    llm.reply.return_value = "Let's take this one step at a time."

    conversation, reply, emotion_display = chat_service.send_message(
        db=db,
        user_id="test-user",
        text="I'm scared about my exams.",
        conversation_id=None,
        llm=llm,
        history_limit=10,
    )

    assert reply == "Let's take this one step at a time."
    assert conversation is not None

    messages = llm.reply.call_args.args[0]
    emotion_messages = [
        message for message in messages
        if message["role"] == "system"
        and "Optional emotion-model estimate" in message["content"]
    ]

    assert len(emotion_messages) == 1
    assert "fear" in emotion_messages[0]["content"]
    assert "95%" in emotion_messages[0]["content"]


def test_emotion_failure_does_not_break_chat(db, monkeypatch):
    """Chat should continue normally if emotion analysis fails."""

    def fail_emotion_analysis(text):
        raise RuntimeError("Simulated emotion-model failure")

    monkeypatch.setattr(
        chat_service,
        "analyze_emotion",
        fail_emotion_analysis,
    )

    llm = Mock()
    llm.reply.return_value = "I'm here to listen."

    conversation, reply, emotion_display = chat_service.send_message(
        db=db,
        user_id="test-user",
        text="I had a difficult day.",
        conversation_id=None,
        llm=llm,
        history_limit=10,
    )

    assert reply == "I'm here to listen."
    assert conversation is not None

    messages = llm.reply.call_args.args[0]
    emotion_messages = [
        message for message in messages
        if message["role"] == "system"
        and "Optional emotion-model estimate" in message["content"]
    ]

    assert emotion_messages == []
