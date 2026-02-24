from __future__ import annotations

from app.core.config import Settings
from app.models.schemas import BackendName
from app.services.backends.base import TTSBackend
from app.services.backends.elevenlabs_backend import ElevenLabsBackend
from app.services.backends.google_tts_backend import GoogleTTSBackend
from app.services.backends.pyttsx3_backend import Pyttsx3Backend


class TTSBackendFactory:
    def __init__(self, settings: Settings):
        self.settings = settings

    def create(self, backend: BackendName) -> TTSBackend:
        if backend == BackendName.ELEVENLABS:
            return ElevenLabsBackend(
                api_key=self.settings.elevenlabs_api_key,
                default_voice_id=self.settings.elevenlabs_default_voice_id,
                model_id=self.settings.elevenlabs_model_id,
            )
        if backend == BackendName.GOOGLE:
            return GoogleTTSBackend()
        if backend == BackendName.PYTTSX3:
            return Pyttsx3Backend()

        msg = f"Unsupported backend '{backend}'"
        raise ValueError(msg)
