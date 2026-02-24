from __future__ import annotations

from collections.abc import Sequence

from transformers import pipeline

KNOWN_EMOTIONS = ("anger", "disgust", "fear", "joy", "neutral", "sadness", "surprise")


class EmotionAnalyzer:
    def __init__(self, model_name: str):
        self._classifier = pipeline(
            "text-classification",
            model=model_name,
            top_k=None,
        )

    def analyze(self, text: str) -> dict[str, float]:
        raw_result = self._classifier(text, truncation=True)

        if raw_result and isinstance(raw_result[0], list):
            scored_items = raw_result[0]
        else:
            scored_items = raw_result

        if not isinstance(scored_items, Sequence):
            msg = "Emotion pipeline returned an unexpected payload"
            raise RuntimeError(msg)

        scores: dict[str, float] = {emotion: 0.0 for emotion in KNOWN_EMOTIONS}
        for item in scored_items:
            if not isinstance(item, dict):
                continue
            label = str(item.get("label", "")).lower()
            score = float(item.get("score", 0.0))
            if label:
                scores[label] = score

        total = sum(scores.values())
        if total > 0:
            scores = {label: value / total for label, value in scores.items()}

        return scores
