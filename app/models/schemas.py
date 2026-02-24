from __future__ import annotations

from enum import Enum

from pydantic import BaseModel, Field, field_validator


class BackendName(str, Enum):
    ELEVENLABS = "elevenlabs"
    GOOGLE = "google"
    PYTTSX3 = "pyttsx3"


class AudioFormat(str, Enum):
    MP3 = "mp3"
    WAV = "wav"


class VoiceSettings(BaseModel):
    backend: BackendName = BackendName.PYTTSX3
    output_format: AudioFormat = AudioFormat.MP3

    voice_id: str | None = Field(default=None, description="Voice ID for ElevenLabs/pyttsx3")
    language_code: str = Field(default="en-US", description="Language code for Google TTS")
    voice_name: str | None = Field(default=None, description="Voice name for Google TTS")

    base_rate_wpm: int = Field(default=170, ge=80, le=320)
    base_pitch_semitones: float = Field(default=0.0, ge=-12.0, le=12.0)
    base_volume_db: float = Field(default=0.0, ge=-20.0, le=20.0)

    sample_rate_hz: int = Field(default=24000, ge=8000, le=48000)
    enable_audio_tags: bool = True


class ProcessRequest(BaseModel):
    text: str = Field(min_length=1, max_length=5000)
    voice_settings: VoiceSettings = Field(default_factory=VoiceSettings)

    @field_validator("text")
    @classmethod
    def validate_text(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            msg = "text must contain non-whitespace characters"
            raise ValueError(msg)
        return cleaned
