from __future__ import annotations

from dataclasses import dataclass
from typing import Mapping

from app.models.prosody import ProsodyModel
from app.models.schemas import VoiceSettings


@dataclass(frozen=True)
class EmotionProsodyRule:
    rate_percent: float
    pitch_semitones: float
    volume_db: float


RULES: dict[str, EmotionProsodyRule] = {
    "joy": EmotionProsodyRule(rate_percent=15.0, pitch_semitones=2.0, volume_db=2.0),
    "anger": EmotionProsodyRule(rate_percent=25.0, pitch_semitones=3.0, volume_db=5.0),
    "sadness": EmotionProsodyRule(rate_percent=-20.0, pitch_semitones=-2.0, volume_db=-3.0),
    "neutral": EmotionProsodyRule(rate_percent=0.0, pitch_semitones=0.0, volume_db=0.0),
}

AUDIO_TAGS: dict[str, str] = {
    "joy": "excited",
    "anger": "frustrated",
    "sadness": "somber",
    "neutral": "calm",
    "surprise": "surprised",
    "fear": "tense",
    "disgust": "displeased",
}


class ProsodyMapper:
    def map_from_emotions(
        self,
        emotion_scores: Mapping[str, float],
        voice_settings: VoiceSettings,
    ) -> ProsodyModel:
        if not emotion_scores:
            dominant_emotion = "neutral"
            confidence = 1.0
        else:
            dominant_emotion, confidence = max(
                emotion_scores.items(),
                key=lambda item: item[1],
            )

        rule = RULES.get(dominant_emotion, RULES["neutral"])

        # Confidence scales the modulation intensity, so low-certainty emotion stays closer
        # to the user-provided base voice profile.
        intensity = confidence if dominant_emotion != "neutral" else 0.0

        rate_delta = rule.rate_percent * intensity
        pitch_delta = rule.pitch_semitones * intensity
        volume_delta = rule.volume_db * intensity

        base_rate = voice_settings.base_rate_wpm
        rate_wpm = round(base_rate * (1 + rate_delta / 100.0))

        return ProsodyModel(
            dominant_emotion=dominant_emotion,
            confidence=confidence,
            rate_wpm=max(80, rate_wpm),
            rate_percent=rate_delta,
            pitch_semitones=voice_settings.base_pitch_semitones + pitch_delta,
            volume_db=voice_settings.base_volume_db + volume_delta,
            audio_tag=AUDIO_TAGS.get(dominant_emotion),
        )
