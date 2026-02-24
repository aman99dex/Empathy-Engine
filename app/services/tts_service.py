from __future__ import annotations

from pathlib import Path
from uuid import uuid4

from app.models.prosody import ProsodyModel
from app.models.schemas import VoiceSettings
from app.services.audio_utils import AudioConverter, cleanup_file
from app.services.tts_factory import TTSBackendFactory


class TTSService:
    def __init__(
        self,
        backend_factory: TTSBackendFactory,
        converter: AudioConverter,
        audio_dir: Path,
    ):
        self.backend_factory = backend_factory
        self.converter = converter
        self.audio_dir = audio_dir

    def synthesize(self, text: str, voice_settings: VoiceSettings, prosody: ProsodyModel) -> Path:
        self.audio_dir.mkdir(parents=True, exist_ok=True)

        backend = self.backend_factory.create(voice_settings.backend)
        request_id = uuid4().hex

        native_path = self.audio_dir / f"{request_id}_native.{backend.native_format}"
        final_path = self.audio_dir / f"{request_id}.{voice_settings.output_format.value}"

        backend.synthesize(text, prosody, voice_settings, native_path)

        if backend.native_format != voice_settings.output_format.value:
            self.converter.convert(native_path, final_path, voice_settings.output_format.value)
            cleanup_file(native_path)
        else:
            native_path.rename(final_path)

        return final_path
