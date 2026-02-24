from __future__ import annotations

from html import escape
from pathlib import Path
from typing import Iterator

from app.models.prosody import ProsodyModel
from app.models.schemas import VoiceSettings
from app.services.backends.base import TTSBackend


class GoogleTTSBackend(TTSBackend):
    native_format = "mp3"

    def synthesize(
        self,
        text: str,
        prosody: ProsodyModel,
        voice_settings: VoiceSettings,
        output_path: Path,
    ) -> Path:
        try:
            from google.cloud import texttospeech
        except ImportError as exc:
            msg = "google-cloud-texttospeech package is required for the google backend"
            raise RuntimeError(msg) from exc

        client = texttospeech.TextToSpeechClient()
        ssml = "".join(self.iter_ssml_chunks(text, prosody, voice_settings.base_rate_wpm))

        synthesis_input = texttospeech.SynthesisInput(ssml=ssml)
        voice_kwargs: dict[str, str] = {"language_code": voice_settings.language_code}
        if voice_settings.voice_name:
            voice_kwargs["name"] = voice_settings.voice_name
        voice_params = texttospeech.VoiceSelectionParams(**voice_kwargs)

        audio_encoding = (
            texttospeech.AudioEncoding.MP3
            if output_path.suffix.lower().endswith("mp3")
            else texttospeech.AudioEncoding.LINEAR16
        )

        audio_config = texttospeech.AudioConfig(
            audio_encoding=audio_encoding,
            sample_rate_hertz=voice_settings.sample_rate_hz,
        )

        response = client.synthesize_speech(
            request={
                "input": synthesis_input,
                "voice": voice_params,
                "audio_config": audio_config,
            }
        )

        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_bytes(response.audio_content)
        return output_path

    @staticmethod
    def iter_ssml_chunks(
        text: str,
        prosody: ProsodyModel,
        base_rate_wpm: int,
    ) -> Iterator[str]:
        base_rate = max(base_rate_wpm, 1)
        relative_rate_pct = int(round((prosody.rate_wpm / base_rate) * 100))
        relative_rate_pct = max(20, min(200, relative_rate_pct))

        pitch = f"{prosody.pitch_semitones:+.2f}st"
        volume = f"{prosody.volume_db:+.2f}dB"

        yield "<speak>"
        yield f'<prosody rate="{relative_rate_pct}%" pitch="{pitch}" volume="{volume}">'
        yield escape(text)
        yield "</prosody>"
        yield "</speak>"
