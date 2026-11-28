
from __future__ import annotations

import json
import logging
from pathlib import Path
from threading import Lock
from typing import Any

import numpy as np
import torch
from transformers import AutoModelForSequenceClassification, AutoTokenizer

from app.core.config import get_settings

logger = logging.getLogger(__name__)

EMOTION_MODEL_NAME = "V4_25_Emotion_Model"

# Exact 25-label set from V4_25_Emotion_Model/labels.json.
EMOTION_LABELS: tuple[str, ...] = (
    "admiration",
    "amusement",
    "anger",
    "annoyance",
    "approval",
    "caring",
    "confusion",
    "curiosity",
    "desire",
    "disappointment",
    "disapproval",
    "disgust",
    "embarrassment",
    "excitement",
    "fear",
    "gratitude",
    "joy",
    "love",
    "nervousness",
    "neutral",
    "optimism",
    "realization",
    "remorse",
    "sadness",
    "surprise",
)

VALID_EMOTIONS: frozenset[str] = frozenset(EMOTION_LABELS)

DEFAULT_MAX_LENGTH = 64
DISCLAIMER_NOTE = (
    "Text-emotion probabilities only; not a clinical or mental-health assessment."
)


def resolve_model_dir() -> Path:
    """Resolve the local V4_25_Emotion_Model directory."""
    configured = get_settings().emotion_model_dir.strip()
    if configured:
        return Path(configured).expanduser().resolve()

    repo_root_candidate = (
        Path(__file__).resolve().parents[3] / EMOTION_MODEL_NAME
    )
    if repo_root_candidate.is_dir():
        return repo_root_candidate

    backend_candidate = (
        Path(__file__).resolve().parents[2] / EMOTION_MODEL_NAME
    )
    if backend_candidate.is_dir():
        return backend_candidate

    return repo_root_candidate


class EmotionEnsembleService:
    """
    Thread-safe singleton service for the 3-model RoBERTa emotion ensemble
    (m0, m1, m2) located in ./V4_25_Emotion_Model.
    """

    _instance: EmotionEnsembleService | None = None
    _instance_lock: Lock = Lock()

    def __new__(cls) -> EmotionEnsembleService:
        if cls._instance is None:
            with cls._instance_lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
                    cls._instance._initialized = False
        return cls._instance

    def __init__(self) -> None:
        if getattr(self, "_initialized", False):
            return
        self._load_lock = Lock()
        self._loaded = False
        self.model_dir: Path | None = None
        self.device: str = "cuda" if torch.cuda.is_available() else "cpu"
        self.tokenizer: Any = None
        self.models: list[Any] = []
        self.labels: list[str] = list(EMOTION_LABELS)
        self.thresholds: dict[str, float] = {}
        self.max_length: int = DEFAULT_MAX_LENGTH
        self._initialized = True

    @property
    def is_loaded(self) -> bool:
        return self._loaded and self.tokenizer is not None and len(self.models) > 0

    def load(self, model_dir: Path | None = None) -> EmotionEnsembleService:
        """Load tokenizer, labels, thresholds, and ensemble models once."""
        if self.is_loaded and (model_dir is None or model_dir == self.model_dir):
            return self

        with self._load_lock:
            target_dir = model_dir or resolve_model_dir()
            if self.is_loaded and target_dir == self.model_dir:
                return self

            if not target_dir.is_dir():
                raise FileNotFoundError(
                    f"Emotion model directory not found: {target_dir}"
                )

            tokenizer_dir = target_dir / "tokenizer"
            models_dir = target_dir / "models"
            labels_path = target_dir / "labels.json"
            thresholds_path = target_dir / "thresholds.json"
            training_config_path = target_dir / "training_config.json"

            if not tokenizer_dir.is_dir():
                raise FileNotFoundError(
                    f"Tokenizer directory not found: {tokenizer_dir}"
                )
            if not models_dir.is_dir():
                raise FileNotFoundError(
                    f"Ensemble models directory not found: {models_dir}"
                )

            with labels_path.open("r", encoding="utf-8") as fh:
                labels = json.load(fh)
            with thresholds_path.open("r", encoding="utf-8") as fh:
                thresholds = json.load(fh)

            max_length = DEFAULT_MAX_LENGTH
            if training_config_path.is_file():
                with training_config_path.open("r", encoding="utf-8") as fh:
                    training_cfg = json.load(fh)
                    max_length = int(training_cfg.get("max_length", DEFAULT_MAX_LENGTH))

            device = "cuda" if torch.cuda.is_available() else "cpu"

            tokenizer = AutoTokenizer.from_pretrained(
                str(tokenizer_dir),
                local_files_only=True,
            )

            model_subdirs = sorted(
                path for path in models_dir.iterdir()
                if path.is_dir() and not path.name.startswith(".")
            )
            if not model_subdirs:
                raise FileNotFoundError(
                    f"No ensemble model subdirectories found in: {models_dir}"
                )

            models = [
                AutoModelForSequenceClassification.from_pretrained(
                    str(subdir),
                    local_files_only=True,
                ).to(device).eval()
                for subdir in model_subdirs
            ]

            self.model_dir = target_dir
            self.device = device
            self.tokenizer = tokenizer
            self.models = models
            self.labels = list(labels)
            self.thresholds = {str(k): float(v) for k, v in thresholds.items()}
            self.max_length = max_length
            self._loaded = True

            logger.info(
                "Loaded %s ensemble (%d models) on device=%s",
                EMOTION_MODEL_NAME,
                len(self.models),
                self.device,
            )

        return self

    def _compute_ensemble_probabilities(
        self,
        texts: list[str],
        batch_size: int = 64,
    ) -> np.ndarray:
        self.load()
        chunks: list[np.ndarray] = []

        for start in range(0, len(texts), batch_size):
            batch_texts = texts[start : start + batch_size]
            encoded = self.tokenizer(
                batch_texts,
                truncation=True,
                max_length=self.max_length,
                padding=True,
                return_tensors="pt",
            ).to(self.device)

            with torch.inference_mode():
                model_probs = [
                    torch.sigmoid(model(**encoded).logits).float().cpu().numpy()
                    for model in self.models
                ]
            chunks.append(np.mean(model_probs, axis=0))

        return np.vstack(chunks)

    def _format_prediction(self, prob_vector: np.ndarray) -> dict[str, Any]:
        probabilities = {
            label: round(float(prob_vector[idx]), 6)
            for idx, label in enumerate(self.labels)
        }

        detected = [
            {
                "emotion": label,
                "probability": round(probabilities[label], 4),
                "threshold": round(float(self.thresholds[label]), 4),
            }
            for label in self.labels
            if probabilities[label] >= float(self.thresholds[label])
        ]
        detected.sort(key=lambda item: -item["probability"])

        low_confidence = len(detected) == 0
        if low_confidence:
            top_label = max(probabilities, key=probabilities.__getitem__)
            detected = [
                {
                    "emotion": top_label,
                    "probability": round(probabilities[top_label], 4),
                    "threshold": round(float(self.thresholds[top_label]), 4),
                }
            ]

        # Prefer the strongest non-neutral threshold-passing emotion as primary label
        # when neutral and another active emotion co-occur.
        non_neutral_detected = [
            item for item in detected if item["emotion"] != "neutral"
        ]
        primary = non_neutral_detected[0] if non_neutral_detected else detected[0]

        top3 = [
            {"emotion": label, "probability": round(prob, 4)}
            for label, prob in sorted(
                probabilities.items(),
                key=lambda kv: -kv[1],
            )[:3]
        ]

        return {
            "emotion": primary["emotion"],
            "confidence": round(float(primary["probability"]), 4),
            "detected": detected,
            "top3": top3,
            "probabilities": probabilities,
            "low_confidence": low_confidence,
            "model": EMOTION_MODEL_NAME,
            "ensemble_size": len(self.models),
            "device": self.device,
            "is_diagnostic": False,
            "note": DISCLAIMER_NOTE,
        }

    def predict_batch(
        self,
        texts: list[str],
        batch_size: int = 64,
    ) -> list[dict[str, Any]]:
        if not isinstance(texts, list):
            raise ValueError("texts must be a list of strings.")
        if not texts:
            return []

        cleaned = []
        for text in texts:
            if not isinstance(text, str) or not text.strip():
                raise ValueError("Text must not be empty.")
            cleaned.append(text.strip())

        probs_matrix = self._compute_ensemble_probabilities(
            cleaned,
            batch_size=batch_size,
        )
        return [self._format_prediction(row) for row in probs_matrix]

    def predict(self, text: str) -> dict[str, Any]:
        if not isinstance(text, str) or not text.strip():
            raise ValueError("Text must not be empty.")
        return self.predict_batch([text.strip()])[0]


def get_emotion_service() -> EmotionEnsembleService:
    """Return the singleton EmotionEnsembleService instance."""
    return EmotionEnsembleService()


def load_emotion_model() -> EmotionEnsembleService:
    """Ensure the singleton V4_25_Emotion_Model ensemble is loaded into memory."""
    return get_emotion_service().load()


def analyze_emotion(text: str) -> dict[str, Any]:
    """
    Predict multi-label emotion probabilities using the V4_25_Emotion_Model
    3-model RoBERTa ensemble.

    This is an emotion estimate, not a mental-health diagnosis
    or a clinical self-harm risk assessment.
    """
    return get_emotion_service().predict(text)
