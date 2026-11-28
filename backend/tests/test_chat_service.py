
from unittest.mock import Mock

from app.services import chat_service
from app.services.risk_analysis_service import (
    analyse_assessment,
    assess_emotion_distress,
)


def test_confident_emotion_is_added_to_llm_context(db, monkeypatch):
    """A confident emotion prediction should be passed to the LLM."""
    monkeypatch.setattr(
        chat_service,
        "analyze_emotion",
        lambda text: {
            "emotion": "fear",
            "confidence": 0.95,
            "detected": [
                {"emotion": "fear", "probability": 0.95, "threshold": 0.275}
            ],
            "top3": [{"emotion": "fear", "probability": 0.95}],
            "low_confidence": False,
            "model": "V4_25_Emotion_Model",
            "is_diagnostic": False,
        },
    )

    llm = Mock()
    llm.reply.return_value = "Let's take this one step at a time."

    conversation, reply, emotion_display, risk_summary = chat_service.send_message(
        db=db,
        user_id="test-user",
        text="I'm scared about my exams.",
        conversation_id=None,
        llm=llm,
        history_limit=10,
    )

    assert reply == "Let's take this one step at a time."
    assert conversation is not None
    assert emotion_display is not None
    assert emotion_display["label"] == "fear"
    assert risk_summary is not None
    assert risk_summary["elevated"] is True
    assert risk_summary["risk_level"] == "high"
    assert "high_distress_emotion:fear" in risk_summary["risk_flags"]

    messages = llm.reply.call_args.args[0]
    emotion_messages = [
        message for message in messages
        if message["role"] == "system"
        and "Optional emotion-model estimate" in message["content"]
    ]
    distress_messages = [
        message for message in messages
        if message["role"] == "system"
        and "Distress-escalation signal detected" in message["content"]
    ]

    assert len(emotion_messages) == 1
    assert "fear" in emotion_messages[0]["content"]
    assert "95%" in emotion_messages[0]["content"]
    assert len(distress_messages) == 1


def test_v4_25_emotion_distress_runs_even_when_display_disabled(db, monkeypatch):
    """Every incoming user message is scored even when emotion display is hidden."""
    monkeypatch.setattr(
        chat_service,
        "analyze_emotion",
        lambda text: {
            "emotion": "remorse",
            "confidence": 0.58,
            "detected": [
                {"emotion": "remorse", "probability": 0.58, "threshold": 0.3},
                {"emotion": "nervousness", "probability": 0.42, "threshold": 0.25},
            ],
            "top3": [
                {"emotion": "remorse", "probability": 0.58},
                {"emotion": "nervousness", "probability": 0.42},
                {"emotion": "sadness", "probability": 0.35},
            ],
            "low_confidence": False,
            "model": "V4_25_Emotion_Model",
            "is_diagnostic": False,
        },
    )

    llm = Mock()
    llm.reply.return_value = "It sounds like you're carrying a heavy load right now."

    conversation, reply, emotion_display, risk_summary = chat_service.send_message(
        db=db,
        user_id="test-user",
        text="I feel so guilty and anxious about letting everyone down.",
        conversation_id=None,
        llm=llm,
        history_limit=10,
        show_emotion=False,
        analyze_for_wellbeing=False,
    )

    assert reply == "It sounds like you're carrying a heavy load right now."
    assert conversation is not None
    assert emotion_display is None
    assert risk_summary is not None
    assert risk_summary["elevated"] is True
    assert risk_summary["risk_level"] == "high"
    assert "elevated_distress_risk" in risk_summary["risk_flags"]
    assert "multiple_distress_emotions_detected" in risk_summary["risk_flags"]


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

    conversation, reply, emotion_display, risk_summary = chat_service.send_message(
        db=db,
        user_id="test-user",
        text="I had a difficult day.",
        conversation_id=None,
        llm=llm,
        history_limit=10,
    )

    assert reply == "I'm here to listen."
    assert conversation is not None
    assert emotion_display is None
    assert risk_summary is None

    messages = llm.reply.call_args.args[0]
    emotion_messages = [
        message for message in messages
        if message["role"] == "system"
        and "Optional emotion-model estimate" in message["content"]
    ]

    assert emotion_messages == []


def test_assess_emotion_distress_flags_high_and_low_distress():
    """High-distress labels should escalate; positive labels should stay low risk."""
    high_result = assess_emotion_distress(
        {
            "emotion": "nervousness",
            "confidence": 0.44,
            "detected": [
                {"emotion": "nervousness", "probability": 0.44, "threshold": 0.25}
            ],
            "low_confidence": False,
        }
    )
    assert high_result["elevated"] is True
    assert high_result["risk_level"] == "elevated"
    assert "high_distress_emotion:nervousness" in high_result["risk_flags"]

    low_result = assess_emotion_distress(
        {
            "emotion": "gratitude",
            "confidence": 0.85,
            "detected": [
                {"emotion": "gratitude", "probability": 0.85, "threshold": 0.6}
            ],
            "low_confidence": False,
        }
    )
    assert low_result["elevated"] is False
    assert low_result["risk_level"] == "low"
    assert low_result["risk_flags"] == []


def test_analyse_assessment_populates_safety_flags_for_high_distress():
    """Repeated high-distress emotions in assessment data should raise safety_flags."""
    analysis = analyse_assessment(
        {
            "signals": {
                "mood": {"total_checkins": 0},
                "emotion": {
                    "total_records": 6,
                    "emotion_distribution": {
                        "sadness": 2,
                        "nervousness": 2,
                        "remorse": 1,
                        "neutral": 1,
                    },
                },
                "sentiment": {"overall": {"total_analyzed": 0}},
            }
        }
    )

    assert "distress_emotions_frequently_detected" in analysis["detected_signals"]
    assert "elevated_distress_emotion_pattern" in analysis["safety_flags"]
    assert "frequent_high_distress_emotion:sadness" in analysis["safety_flags"]
    assert "frequent_high_distress_emotion:nervousness" in analysis["safety_flags"]
