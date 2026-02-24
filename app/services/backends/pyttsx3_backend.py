from __future__ import annotations

import contextlib
import math
from pathlib import Path

from app.models.prosody import ProsodyModel
from app.models.schemas import VoiceSettings
from app.services.backends.base import TTSBackend


class Pyttsx3Backend(TTSBackend):
    native_format = "wav"

    def synthesize(
        self,
        text: str,
        prosody: ProsodyModel,
        voice_settings: VoiceSettings,
        output_path: Path,
    ) -> Path:
        try:
            import pyttsx3
        except ImportError as exc:
            msg = "pyttsx3 package is required for the pyttsx3 backend"
            raise RuntimeError(msg) from exc

        engine = pyttsx3.init()

        def on_started_word(name: str, location: int, length: int) -> None:
            _ = (name, location, length)

        def on_finished_word(name: str, completed: bool) -> None:
            _ = (name, completed)

        def on_finished_utterance(name: str, completed: bool) -> None:
            _ = (name, completed)

        engine.connect("started-word", on_started_word)
        try:
            engine.connect("finished-word", on_finished_word)
        except Exception:
            # Some drivers expose only finished-utterance; keep a callback either way.
            engine.connect("finished-utterance", on_finished_utterance)

        if voice_settings.voice_id:
            engine.setProperty("voice", voice_settings.voice_id)

        engine.setProperty("rate", prosody.rate_wpm)
        engine.setProperty("volume", self._db_to_volume_scalar(prosody.volume_db))

        # pyttsx3 pitch support is engine/driver dependent; apply opportunistically.
        try:
            base_pitch = engine.getProperty("pitch")
            if isinstance(base_pitch, (int, float)):
                semitone_ratio = 2 ** (prosody.pitch_semitones / 12.0)
                engine.setProperty("pitch", int(base_pitch * semitone_ratio))
        except Exception:
            pass

        output_path.parent.mkdir(parents=True, exist_ok=True)
        engine.save_to_file(text, str(output_path))
        engine.runAndWait()
        engine.stop()

        # macOS pyttsx3 (nsss driver) outputs AIFF regardless of extension.
        # Browsers can't play AIFF, so convert to real WAV if needed.
        self._ensure_wav(output_path)

        return output_path

    @staticmethod
    def _ensure_wav(path: Path) -> None:
        """If the file is actually AIFF/AIFC (macOS), convert to WAV via ffmpeg."""
        import os
        import shutil
        import subprocess
        import tempfile

        try:
            with open(path, "rb") as f:
                header = f.read(4)
            if header != b"FORM":
                return  # Already WAV or other format

            # Convert AIFF -> WAV using ffmpeg
            tmp_fd, tmp_path = tempfile.mkstemp(suffix=".wav")
            os.close(tmp_fd)  # Close fd so ffmpeg can write to the path
            try:
                subprocess.run(
                    ["ffmpeg", "-y", "-i", str(path), "-acodec", "pcm_s16le",
                     "-ar", "22050", tmp_path],
                    capture_output=True, check=True, timeout=15,
                )
                shutil.move(tmp_path, str(path))
            except Exception:
                with contextlib.suppress(FileNotFoundError):
                    Path(tmp_path).unlink()
        except Exception:
            pass

    @staticmethod
    def _db_to_volume_scalar(volume_db: float) -> float:
        scalar = math.pow(10.0, volume_db / 20.0)
        return max(0.0, min(1.0, scalar))
