
from pathlib import Path
from threading import Lock

import torch
from transformers import AutoModelForSequenceClassification, AutoTokenizer


MODEL_PATH = (
    Path(__file__).resolve().parents[2]
    / "models"
    / "sentiment_model"
)

_model = None
_tokenizer = None
_model_lock = Lock()

LABEL_MAP = {
    0: "negative",
    1: "neutral",
    2: "positive",
}


def load_sentiment_model():
    """Load the local pretrained sentiment model once."""
    global _model, _tokenizer

    if _model is not None and _tokenizer is not None:
        return _tokenizer, _model

    with _model_lock:
        if _model is None or _tokenizer is None:
            if not MODEL_PATH.is_dir():
                raise FileNotFoundError(
                    f"Sentiment model directory not found: {MODEL_PATH}"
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


def analyze_sentiment(text: str) -> dict:
    """Predict positive, neutral or negative sentiment."""

    if not isinstance(text, str) or not text.strip():
        raise ValueError("Text must not be empty.")

    tokenizer, model = load_sentiment_model()

    inputs = tokenizer(
        text.strip(),
        return_tensors="pt",
        truncation=True,
        max_length=512,
    )

    with torch.inference_mode():
        logits = model(**inputs).logits
        probabilities = torch.softmax(logits, dim=-1)[0]

    predicted_id = int(probabilities.argmax().item())

    label = model.config.id2label.get(
        predicted_id,
        model.config.id2label.get(str(predicted_id), ""),
    )

    label = str(label).lower()

    # Standardize model output labels.
    if label not in {"negative", "neutral", "positive"}:
        label = LABEL_MAP.get(predicted_id)

    if label is None:
        raise ValueError("Unexpected sentiment model output.")

    scores = {
        LABEL_MAP[index]: round(float(probabilities[index].item()), 4)
        for index in range(len(probabilities))
    }

    return {
        "sentiment": label,
        "confidence": round(
            float(probabilities[predicted_id].item()), 4
        ),
        "scores": scores,
        "model": "cardiffnlp/twitter-roberta-base-sentiment-latest",
        "is_diagnostic": False,
    }


def analyze_sentiment_batch(texts: list[str]) -> list[dict]:
    """Analyse multiple texts in one model invocation."""

    if not isinstance(texts, list):
        raise ValueError("texts must be a list.")

    if not texts:
        return []

    if any(not isinstance(text, str) or not text.strip() for text in texts):
        raise ValueError("All texts must be non-empty strings.")

    tokenizer, model = load_sentiment_model()

    inputs = tokenizer(
        texts,
        return_tensors="pt",
        truncation=True,
        max_length=512,
        padding=True,
    )

    with torch.inference_mode():
        logits = model(**inputs).logits
        probabilities = torch.softmax(logits, dim=-1)

    results = []

    for row in probabilities:
        predicted_id = int(row.argmax().item())

        label = model.config.id2label.get(
            predicted_id,
            model.config.id2label.get(str(predicted_id), ""),
        )
        label = str(label).lower()

        if label not in {"negative", "neutral", "positive"}:
            label = LABEL_MAP.get(predicted_id)

        if label is None:
            raise ValueError("Unexpected sentiment model output.")

        results.append({
            "sentiment": label,
            "confidence": round(float(row[predicted_id].item()), 4),
            "scores": {
                LABEL_MAP[index]: round(float(row[index].item()), 4)
                for index in range(len(row))
            },
            "model": "cardiffnlp/twitter-roberta-base-sentiment-latest",
            "is_diagnostic": False,
        })

    return results
