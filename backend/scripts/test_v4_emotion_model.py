"""
Quick verification script for the V4_25_Emotion_Model singleton service
and distress-risk mapping against sample user messages.

Run from the backend directory:
    python scripts/test_v4_emotion_model.py
"""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.services.emotion_service import (  # noqa: E402
    analyze_emotion,
    get_emotion_service,
    load_emotion_model,
)
from app.services.risk_analysis_service import assess_emotion_distress  # noqa: E402

SAMPLE_MESSAGES = [
    "I feel hopeless and overwhelmed with grief lately, nothing seems to help.",
    "I'm terrified about my upcoming exams and my heart won't stop racing.",
    "I really regret how I reacted yesterday, I feel awful and guilty.",
    "Thank you so much for listening, I actually feel a little hopeful today!",
    "Just checking in for my daily reflection.",
]


def main() -> None:
    t0 = time.perf_counter()
    service = load_emotion_model()
    load_ms = (time.perf_counter() - t0) * 1000.0

    # Verify singleton identity
    assert service is get_emotion_service()
    assert service is load_emotion_model()

    results = []
    for text in SAMPLE_MESSAGES:
        start = time.perf_counter()
        prediction = analyze_emotion(text)
        latency_ms = (time.perf_counter() - start) * 1000.0
        risk = assess_emotion_distress(prediction)

        results.append(
            {
                "text": text,
                "latency_ms": round(latency_ms, 2),
                "emotion": prediction["emotion"],
                "confidence": prediction["confidence"],
                "detected": prediction["detected"],
                "top3": prediction["top3"],
                "low_confidence": prediction["low_confidence"],
                "model": prediction["model"],
                "device": prediction["device"],
                "risk": risk,
            }
        )

    output = {
        "model_loaded": service.is_loaded,
        "device": service.device,
        "ensemble_size": len(service.models),
        "cold_load_ms": round(load_ms, 2),
        "samples": results,
    }
    print(json.dumps(output, indent=2))


if __name__ == "__main__":
    main()
