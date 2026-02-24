from __future__ import annotations

from pathlib import Path

from app.models.prosody import ProsodyModel
from app.models.schemas import VoiceSettings
from app.services.backends.base import TTSBackend


class ElevenLabsBackend(TTSBackend):
    native_format = "mp3"

    def __init__(
        self,
        *,
        api_key: str | None,
        default_voice_id: str | None,
        model_id: str,
    ):
        self.api_key = api_key
        self.default_voice_id = default_voice_id
        self.model_id = model_id

    def synthesize(
        self,
        text: str,
        prosody: ProsodyModel,
        voice_settings: VoiceSettings,
        output_path: Path,
    ) -> Path:
        if not self.api_key:
            msg = "ELEVENLABS_API_KEY is not configured"
            raise RuntimeError(msg)

        voice_id = voice_settings.voice_id or self.default_voice_id
        if not voice_id:
            msg = "No ElevenLabs voice id provided (voice_settings.voice_id or ELEVENLABS_DEFAULT_VOICE_ID)"
            raise RuntimeError(msg)

        try:
            from elevenlabs import ElevenLabs
        except ImportError as exc:
            msg = "elevenlabs package is required for the elevenlabs backend"
            raise RuntimeError(msg) from exc

        prompt_text = self._with_audio_tag(text, prosody, voice_settings)

        client = ElevenLabs(api_key=self.api_key)
        audio_stream = client.text_to_speech.convert(
            voice_id=voice_id,
            model_id=self.model_id,
            text=prompt_text,
            output_format="mp3_44100_128",
        )

        output_path.parent.mkdir(parents=True, exist_ok=True)
        with output_path.open("wb") as f:
            for chunk in audio_stream:
                if chunk:
                    f.write(chunk)

        return output_path

    @staticmethod
    def _with_audio_tag(text: str, prosody: ProsodyModel, voice_settings: VoiceSettings) -> str:
        if not voice_settings.enable_audio_tags or not prosody.audio_tag:
            return text
        return f"[{prosody.audio_tag}] {text}"
