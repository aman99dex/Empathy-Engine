from __future__ import annotations

from pydantic import BaseModel, Field


class ProsodyModel(BaseModel):
    dominant_emotion: str
    confidence: float = Field(ge=0.0, le=1.0)
    rate_wpm: int = Field(ge=50, le=400)
    rate_percent: float = Field(description="Relative speaking rate delta in percent")
    pitch_semitones: float = Field(description="Pitch adjustment in semitones")
    volume_db: float = Field(description="Volume adjustment in dB")
    audio_tag: str | None = Field(default=None, description="Tag prefix for expressive models")
