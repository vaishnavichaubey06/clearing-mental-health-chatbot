
from pathlib import Path
from threading import Lock

import torch
from transformers import AutoModelForSequenceClassification, AutoTokenizer


# Resolve the model path relative to the backend project.
MODEL_PATH = (
    Path(__file__).resolve().parents[2]
    / "models"
    / "emotion_model_v2"
    / "emotion_model_v2"
)

_model = None
_tokenizer = None
_model_lock = Lock()


from pathlib import Path
from threading import Lock

import torch
from transformers import AutoModelForSequenceClassification, AutoTokenizer


# Resolve the model path relative to the backend project.
MODEL_PATH = (
    Path(__file__).resolve().parents[2]
    / "models"
    / "emotion_model_v2"
    / "emotion_model_v2"
)

_model = None
_tokenizer = None
_model_lock = Lock()


def load_emotion_model():
    """Load the local emotion model once, when first needed."""
    global _model, _tokenizer

    if _model is not None and _tokenizer is not None:
        return _tokenizer, _model

    with _model_lock:
        if _model is None or _tokenizer is None:
            if not MODEL_PATH.is_dir():
                raise FileNotFoundError(
                    f"Emotion model directory not found: {MODEL_PATH}"
                )

            _tokenizer = AutoTokenizer.from_pretrained(
                str(MODEL_PATH),
                local_files_only=True,
            )

            _model = AutoModelForSequenceClassification.from_pretrained(
                str(MODEL_PATH),
                local_files_only=True,
            )
            _model.eval()

    return _tokenizer, _model


def analyze_emotion(text: str) -> dict:
    """
    Predict one of the model's six emotion labels.

    This is an emotion estimate, not a mental-health diagnosis
    or a self-harm risk assessment.
    """
    if not isinstance(text, str) or not text.strip():
        raise ValueError("Text must not be empty.")

    tokenizer, model = load_emotion_model()

    inputs = tokenizer(
        text.strip(),
        return_tensors="pt",
        truncation=True,
        max_length=512,
    )

    with torch.no_grad():
        logits = model(**inputs).logits
        probabilities = torch.softmax(logits, dim=-1)[0]

    predicted_id = int(probabilities.argmax().item())
    label = model.config.id2label[predicted_id]
    confidence = float(probabilities[predicted_id].item())

    return {
        "emotion": label,
        "confidence": round(confidence, 4),
        "model": "emotion_model_v2",
        "is_diagnostic": False,
    }

def load_emotion_model():
    """Load the local emotion model once, when first needed."""
    global _model, _tokenizer

    if _model is not None and _tokenizer is not None:
        return _tokenizer, _model

    with _model_lock:
        if _model is None or _tokenizer is None:
            if not MODEL_PATH.is_dir():
                raise FileNotFoundError(
                    f"Emotion model directory not found: {MODEL_PATH}"
                )

            _tokenizer = AutoTokenizer.from_pretrained(
                str(MODEL_PATH),
                local_files_only=True,
            )

            _model = AutoModelForSequenceClassification.from_pretrained(
                str(MODEL_PATH),
                local_files_only=True,
            )
            _model.eval()

    return _tokenizer, _model


def analyze_emotion(text: str) -> dict:
    """
    Predict one of the model's six emotion labels.

    This is an emotion estimate, not a mental-health diagnosis
    or a self-harm risk assessment.
    """
    if not isinstance(text, str) or not text.strip():
        raise ValueError("Text must not be empty.")

    tokenizer, model = load_emotion_model()

    inputs = tokenizer(
        text.strip(),
        return_tensors="pt",
        truncation=True,
        max_length=512,
    )

    with torch.no_grad():
        logits = model(**inputs).logits
        probabilities = torch.softmax(logits, dim=-1)[0]

    predicted_id = int(probabilities.argmax().item())
    label = model.config.id2label[predicted_id]
    confidence = float(probabilities[predicted_id].item())

    return {
        "emotion": label,
        "confidence": round(confidence, 4),
        "model": "emotion_model_v2",
        "is_diagnostic": False,
    }
