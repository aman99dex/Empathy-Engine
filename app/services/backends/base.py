from __future__ import annotations

from abc import ABC, abstractmethod
from pathlib import Path

from app.models.prosody import ProsodyModel
from app.models.schemas import VoiceSettings


class TTSBackend(ABC):
    native_format: str

    @abstractmethod
    def synthesize(
        self,
        text: str,
        prosody: ProsodyModel,
        voice_settings: VoiceSettings,
        output_path: Path,
    ) -> Path:
        """Synthesize speech into output_path and return it."""
