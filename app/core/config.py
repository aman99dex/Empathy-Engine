from __future__ import annotations

import os
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path


@dataclass(frozen=True)
class Settings:
    emotion_model_name: str
    audio_temp_dir: Path
    elevenlabs_api_key: str | None
    elevenlabs_default_voice_id: str | None
    elevenlabs_model_id: str
    google_credentials_path: str | None

    @classmethod
    def from_env(cls) -> "Settings":
        return cls(
            emotion_model_name=os.getenv(
                "EMOTION_MODEL_NAME",
                "j-hartmann/emotion-english-distilroberta-base",
            ),
            audio_temp_dir=Path(os.getenv("AUDIO_TEMP_DIR", "/tmp/empathy_engine_audio")),
            elevenlabs_api_key=os.getenv("ELEVENLABS_API_KEY"),
            elevenlabs_default_voice_id=os.getenv("ELEVENLABS_DEFAULT_VOICE_ID"),
            elevenlabs_model_id=os.getenv("ELEVENLABS_MODEL_ID", "eleven_v3"),
            google_credentials_path=os.getenv("GOOGLE_APPLICATION_CREDENTIALS"),
        )


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings.from_env()
