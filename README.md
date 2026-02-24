# The Empathy Engine

The Empathy Engine is a FastAPI service that detects emotion in input text and modulates TTS prosody (rate, pitch, volume) before generating expressive audio.

## Features

- Emotion analysis via `transformers.pipeline` and `j-hartmann/emotion-english-distilroberta-base`
- Full probability dictionary output for all supported emotions
- VAD-inspired prosody mapping with confidence-based intensity scaling
- Pluggable TTS backend factory:
  - ElevenLabs (`eleven_v3` + Audio Tags)
  - Google Cloud TTS (SSML `<speak><prosody>`)
  - `pyttsx3` offline fallback (event hooks)
- Audio output in `.mp3` or `.wav`
- Background cleanup of generated files after response delivery

## Project Structure

```text
app/
  core/
    config.py
  main.py
  models/
    prosody.py
    schemas.py
  services/
    audio_utils.py
    emotion_analyzer.py
    prosody_mapper.py
    tts_factory.py
    tts_service.py
    backends/
      base.py
      elevenlabs_backend.py
      google_tts_backend.py
      pyttsx3_backend.py
```

## Setup

### 1) Prerequisites

- Python 3.10+
- `ffmpeg` installed and available on `PATH` (required by `pydub` for format conversion)

### 2) Install dependencies

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### 3) Configure environment

Create a `.env` file (or export vars directly):

```bash
cp .env.example .env
```

Environment variables:

- `EMOTION_MODEL_NAME`: Hugging Face emotion model (default: `j-hartmann/emotion-english-distilroberta-base`)
- `AUDIO_TEMP_DIR`: Temporary output directory (default: `/tmp/empathy_engine_audio`)
- `ELEVENLABS_API_KEY`: Required for ElevenLabs backend
- `ELEVENLABS_DEFAULT_VOICE_ID`: Optional default ElevenLabs voice
- `ELEVENLABS_MODEL_ID`: ElevenLabs model id (default: `eleven_v3`)
- `GOOGLE_APPLICATION_CREDENTIALS`: Path to Google Cloud service-account JSON

### 4) Run the service

```bash
uvicorn app.main:app --reload
```

Open docs: [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)

## API

### POST `/process`

Request body:

```json
{
  "text": "I can’t believe we finally won this challenge!",
  "voice_settings": {
    "backend": "elevenlabs",
    "output_format": "mp3",
    "voice_id": "EXAVITQu4vr4xnSDxMaL",
    "base_rate_wpm": 170,
    "base_pitch_semitones": 0,
    "base_volume_db": 0,
    "enable_audio_tags": true
  }
}
```

Response:

- Binary audio file (`audio/mpeg` or `audio/wav`)
- Metadata headers:
  - `X-Dominant-Emotion`
  - `X-Emotion-Confidence`
  - `X-Rate-WPM`
  - `X-Pitch-ST`
  - `X-Volume-DB`

## Prosody Mapping Design

1. Emotion probabilities are computed from the transformer model and normalized.
2. Dominant emotion is selected via `argmax(probability)`.
3. Confidence `c` (0-1) scales modulation intensity.
4. Rule deltas are applied to the caller’s base voice settings.

Rule table (requested):

- Joy: `+15% rate`, `+2st pitch`, `+2dB volume`
- Anger: `+25% rate`, `+3st pitch`, `+5dB volume`
- Sadness: `-20% rate`, `-2st pitch`, `-3dB volume`
- Neutral: default/no change

Applied formulas:

- `rate_delta = rule.rate_percent * c`
- `pitch_delta = rule.pitch_semitones * c`
- `volume_delta = rule.volume_db * c`
- `final_rate_wpm = base_rate_wpm * (1 + rate_delta / 100)`
- `final_pitch = base_pitch + pitch_delta`
- `final_volume = base_volume + volume_delta`

## Backend Notes

- ElevenLabs
  - Uses `text_to_speech.convert` with `eleven_v3`
  - Prepends emotion tag (for example `[excited]`, `[frustrated]`) when enabled
- Google Cloud TTS
  - Generates SSML via `<speak><prosody rate=... pitch=... volume=...>`
- pyttsx3
  - Offline fallback writing WAV files
  - Registers `started-word` and completion callbacks for future sync instrumentation

## Audio Conversion

Backends may emit native formats (`mp3` or `wav`). When requested output differs, `pydub` performs conversion using `ffmpeg`.
