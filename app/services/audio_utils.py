from __future__ import annotations

import contextlib
import shutil
from pathlib import Path


class AudioConverter:
    def convert(self, source_path: Path, target_path: Path, target_format: str) -> Path:
        source_ext = source_path.suffix.lower().removeprefix(".")
        target_format = target_format.lower()

        target_path.parent.mkdir(parents=True, exist_ok=True)

        if source_ext == target_format:
            shutil.copy2(source_path, target_path)
            return target_path

        try:
            from pydub import AudioSegment
        except ImportError as exc:
            msg = "pydub is required for cross-format audio conversion"
            raise RuntimeError(msg) from exc

        audio = AudioSegment.from_file(source_path)
        audio.export(target_path, format=target_format)
        return target_path


def cleanup_file(path: str | Path) -> None:
    file_path = Path(path)
    with contextlib.suppress(FileNotFoundError):
        file_path.unlink()
