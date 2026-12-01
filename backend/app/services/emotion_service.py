
import json
from pathlib import Path
from threading import Lock

import torch
import numpy as np
from transformers import AutoModelForSequenceClassification, RobertaTokenizer


# ---------------------------------------------------------
# MODEL CONFIGURATION
# ---------------------------------------------------------

MODEL_PATH = (
    Path(__file__).resolve().parents[2]
    / "models"
    / "emotion_model_25"
)

MODEL_NAME = "emotion_model_25"
MAX_LENGTH = 64

_tokenizer = None
_models = None
_labels = None
_thresholds = None

_model_lock = Lock()
_inference_lock = Lock()


# ---------------------------------------------------------
# LOAD MODEL ENSEMBLE
# ---------------------------------------------------------

def load_emotion_model():
    """
    Load the tokenizer, three model checkpoints,
    emotion labels and thresholds once.
    """
    global _tokenizer, _models, _labels, _thresholds

    if _models is not None:
        return _tokenizer, _models

    with _model_lock:
        if _models is None:

            if not MODEL_PATH.is_dir():
                raise FileNotFoundError(
                    f"Emotion model directory not found: {MODEL_PATH}"
                )

            tokenizer_path = MODEL_PATH / "tokenizer"
            models_path = MODEL_PATH / "models"

            with open(MODEL_PATH / "labels.json", "r", encoding="utf-8") as f:
                labels = json.load(f)

            with open(
                MODEL_PATH / "thresholds.json", "r", encoding="utf-8"
            ) as f:
                thresholds = json.load(f)

            if not isinstance(labels, list) or len(labels) != 25:
                raise ValueError("Expected exactly 25 emotion labels.")

            if len(set(labels)) != 25:
                raise ValueError("Emotion labels must be unique.")

            if not isinstance(thresholds, dict):
                raise ValueError("Invalid emotion thresholds file.")

            if any(
                label not in thresholds
                or not isinstance(thresholds[label], (int, float))
                or not 0 <= thresholds[label] <= 1
                for label in labels
            ):
                raise ValueError("Invalid or missing emotion threshold.")

            # Slow tokenizer avoids the fast-tokenizer compatibility issue.
            tokenizer = RobertaTokenizer.from_pretrained(
                str(tokenizer_path),
                local_files_only=True,
            )

            checkpoint_dirs = sorted(
                path for path in models_path.iterdir()
                if path.is_dir()
            )

            if len(checkpoint_dirs) != 3:
                raise ValueError(
                    f"Expected 3 model checkpoints, found {len(checkpoint_dirs)}."
                )

            device = torch.device(
                "cuda" if torch.cuda.is_available() else "cpu"
            )

            loaded_models = []

            for checkpoint in checkpoint_dirs:

                model = AutoModelForSequenceClassification.from_pretrained(
                    str(checkpoint),
                    local_files_only=True,
                )

                if model.config.num_labels != len(labels):
                    raise ValueError(
                        f"Unexpected label count in {checkpoint.name}."
                    )

                model.to(device)
                model.eval()

                loaded_models.append(model)

            _tokenizer = tokenizer
            _models = loaded_models
            _labels = labels
            _thresholds = thresholds

    return _tokenizer, _models


# ---------------------------------------------------------
# EMOTION PREDICTION
# ---------------------------------------------------------

def analyze_emotion(text: str) -> dict:
    """
    Predict multiple emotions using a three-model ensemble.

    This is a text-based emotion estimate, not a clinical
    diagnosis or mental-health risk assessment.
    """

    if not isinstance(text, str) or not text.strip():
        raise ValueError("Text must not be empty.")

    tokenizer, models = load_emotion_model()

    device = next(models[0].parameters()).device

    inputs = tokenizer(
        text.strip(),
        return_tensors="pt",
        truncation=True,
        max_length=MAX_LENGTH,
        padding=True,
    )

    inputs = {
        key: value.to(device)
        for key, value in inputs.items()
    }

    # Protect CPU/RAM when multiple requests arrive together.
    with _inference_lock:
        with torch.inference_mode():

            model_probabilities = []

            for model in models:
                logits = model(**inputs).logits
                probabilities = torch.sigmoid(logits)
                model_probabilities.append(
                    probabilities.float().cpu().numpy()
                )

            average_probabilities = np.mean(
                model_probabilities,
                axis=0,
            )[0]

    probabilities = {
        label: float(average_probabilities[index])
        for index, label in enumerate(_labels)
    }

    detected = [
        {
            "emotion": label,
            "probability": probabilities[label],
            "threshold": float(_thresholds[label]),
        }
        for label in _labels
        if probabilities[label] >= _thresholds[label]
    ]

    low_confidence = len(detected) == 0

    if low_confidence:
        top_label = max(probabilities, key=probabilities.get)

        detected = [
            {
                "emotion": top_label,
                "probability": probabilities[top_label],
                "threshold": float(_thresholds[top_label]),
            }
        ]

    top3 = sorted(
        probabilities.items(),
        key=lambda item: item[1],
        reverse=True,
    )[:3]

    # Compatibility fields for existing Chat and Journal services.
    primary = max(
        detected,
        key=lambda item: item["probability"],
    )

    return {
        "emotion": primary["emotion"],
        "confidence": round(primary["probability"], 4),
        "model": MODEL_NAME,
        "is_diagnostic": False,

        "detected_emotions": [
            {
                "emotion": item["emotion"],
                "probability": round(item["probability"], 4),
                "threshold": round(item["threshold"], 4),
            }
            for item in detected
        ],

        "top3": [
            {
                "emotion": label,
                "probability": round(probability, 4),
            }
            for label, probability in top3
        ],

        "probabilities": {
            label: round(probability, 4)
            for label, probability in probabilities.items()
        },

        "low_confidence": low_confidence,

        "note": (
            "Text-emotion probabilities only; "
            "not a clinical or mental-health assessment."
        ),
    }
