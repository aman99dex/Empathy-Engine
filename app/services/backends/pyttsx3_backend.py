from __future__ import annotations

import contextlib
import math
import os
import platform
import shutil
import subprocess
import tempfile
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
        output_path.parent.mkdir(parents=True, exist_ok=True)

        if platform.system() == "Darwin":
            return self._synthesize_macos(text, prosody, voice_settings, output_path)
        return self._synthesize_pyttsx3(text, prosody, voice_settings, output_path)

    def _synthesize_macos(
        self,
        text: str,
        prosody: ProsodyModel,
        voice_settings: VoiceSettings,
        output_path: Path,
    ) -> Path:
        """Use macOS `say` command for reliable TTS (avoids pyttsx3 threading issues)."""
        # Build the say command
        cmd = ["say"]

        # Apply speaking rate (say uses words per minute)
        cmd.extend(["-r", str(prosody.rate_wpm)])

        # Voice selection
        if voice_settings.voice_id:
            cmd.extend(["-v", voice_settings.voice_id])

        # Output to AIFF file first, then convert to WAV
        aiff_fd, aiff_path = tempfile.mkstemp(suffix=".aiff")
        os.close(aiff_fd)

        cmd.extend(["-o", aiff_path, "--", text])

        try:
            subprocess.run(cmd, capture_output=True, check=True, timeout=30)

            # Convert AIFF -> WAV using ffmpeg
            subprocess.run(
                ["ffmpeg", "-y", "-i", aiff_path, "-acodec", "pcm_s16le",
                 "-ar", "22050", str(output_path)],
                capture_output=True, check=True, timeout=15,
            )
        finally:
            with contextlib.suppress(FileNotFoundError):
                Path(aiff_path).unlink()

        return output_path

    def _synthesize_pyttsx3(
        self,
        text: str,
        prosody: ProsodyModel,
        voice_settings: VoiceSettings,
        output_path: Path,
    ) -> Path:
        """Fallback: use pyttsx3 on non-macOS platforms."""
        try:
            import pyttsx3
        except ImportError as exc:
            msg = "pyttsx3 package is required for the pyttsx3 backend"
            raise RuntimeError(msg) from exc

        engine = pyttsx3.init()

        if voice_settings.voice_id:
            engine.setProperty("voice", voice_settings.voice_id)

        engine.setProperty("rate", prosody.rate_wpm)
        engine.setProperty("volume", self._db_to_volume_scalar(prosody.volume_db))

        try:
            base_pitch = engine.getProperty("pitch")
            if isinstance(base_pitch, (int, float)):
                semitone_ratio = 2 ** (prosody.pitch_semitones / 12.0)
                engine.setProperty("pitch", int(base_pitch * semitone_ratio))
        except Exception:
            pass

        engine.save_to_file(text, str(output_path))
        engine.runAndWait()
        engine.stop()

        return output_path

    @staticmethod
    def _db_to_volume_scalar(volume_db: float) -> float:
        scalar = math.pow(10.0, volume_db / 20.0)
        return max(0.0, min(1.0, scalar))
