from __future__ import annotations

import os
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import BackgroundTasks, FastAPI, HTTPException
from fastapi.concurrency import run_in_threadpool
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from dotenv import load_dotenv

from app.core.config import get_settings
from app.models.schemas import AudioFormat, ProcessRequest
from app.services.audio_utils import AudioConverter, cleanup_file
from app.services.emotion_analyzer import EmotionAnalyzer
from app.services.prosody_mapper import ProsodyMapper
from app.services.tts_factory import TTSBackendFactory
from app.services.tts_service import TTSService

load_dotenv()

STATIC_DIR = Path(__file__).resolve().parent / "static"


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()

    if settings.google_credentials_path:
        os.environ.setdefault("GOOGLE_APPLICATION_CREDENTIALS", settings.google_credentials_path)

    settings.audio_temp_dir.mkdir(parents=True, exist_ok=True)

    app.state.settings = settings
    app.state.emotion_analyzer = EmotionAnalyzer(settings.emotion_model_name)
    app.state.prosody_mapper = ProsodyMapper()
    app.state.tts_service = TTSService(
        backend_factory=TTSBackendFactory(settings),
        converter=AudioConverter(),
        audio_dir=settings.audio_temp_dir,
    )

    yield


app = FastAPI(
    title="The Empathy Engine",
    version="1.0.0",
    lifespan=lifespan,
    description="Emotion-aware text-to-speech modulation service",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=[
        "X-Dominant-Emotion",
        "X-Emotion-Confidence",
        "X-Rate-WPM",
        "X-Pitch-ST",
        "X-Volume-DB",
    ],
)

# Serve static assets (CSS, JS)
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")


# ── Root: serve the web UI ───────────────────────────────────
@app.get("/", response_class=HTMLResponse)
async def root():
    return (STATIC_DIR / "index.html").read_text(encoding="utf-8")


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}


# ── Analyze: return full emotion scores as JSON ──────────────
class AnalyzeRequest(BaseModel):
    text: str = Field(min_length=1, max_length=5000)


@app.post("/analyze")
async def analyze(request: AnalyzeRequest):
    scores = await run_in_threadpool(app.state.emotion_analyzer.analyze, request.text)
    dominant = max(scores, key=scores.get)
    return {"scores": scores, "dominant": dominant, "confidence": scores[dominant]}


@app.post("/process", response_class=FileResponse)
async def process(request: ProcessRequest, background_tasks: BackgroundTasks) -> FileResponse:
    try:
        emotion_scores = await run_in_threadpool(app.state.emotion_analyzer.analyze, request.text)
        prosody = app.state.prosody_mapper.map_from_emotions(
            emotion_scores,
            request.voice_settings,
        )
        output_path = await run_in_threadpool(
            app.state.tts_service.synthesize,
            request.text,
            request.voice_settings,
            prosody,
        )
    except RuntimeError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Processing failed: {exc}") from exc

    background_tasks.add_task(cleanup_file, output_path)

    media_type = "audio/mpeg" if request.voice_settings.output_format == AudioFormat.MP3 else "audio/wav"
    headers = {
        "X-Dominant-Emotion": prosody.dominant_emotion,
        "X-Emotion-Confidence": f"{prosody.confidence:.3f}",
        "X-Rate-WPM": str(prosody.rate_wpm),
        "X-Pitch-ST": f"{prosody.pitch_semitones:.2f}",
        "X-Volume-DB": f"{prosody.volume_db:.2f}",
    }

    return FileResponse(
        path=output_path,
        media_type=media_type,
        filename=f"empathy_output.{request.voice_settings.output_format.value}",
        headers=headers,
        background=background_tasks,
    )
