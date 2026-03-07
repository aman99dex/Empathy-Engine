# 🎭 The Empathy Engine


> **Emotion-aware text-to-speech** — Type anything, and it speaks back with the right emotion.

The Empathy Engine analyzes the emotion in your text (joy, anger, sadness, fear, surprise, disgust, or neutral) and adjusts the speaking voice's **rate**, **pitch**, and **volume** to match — all **100% offline**, no API keys required.

<div align="center">

![Landing Page](docs/screenshot_landing.png)

</div>

---

## ✨ Features

| Feature | Description |
|---|---|
| 🧠 **Emotion Detection** | Uses `j-hartmann/emotion-english-distilroberta-base` transformer model to classify text into 7 emotions |
| 🎙️ **Emotion-Aware TTS** | Automatically adjusts speaking rate, pitch, and volume based on detected emotion |
| 📊 **Real-time Visualization** | Waveform display, emotion confidence bars, and prosody ring indicators |
| 🔌 **Pluggable Backends** | Supports `pyttsx3` (offline), ElevenLabs, and Google Cloud TTS |
| 💻 **Beautiful Web UI** | Dark-mode glassmorphism interface with preset emotion buttons |
| 🔒 **Fully Offline** | After initial model download, everything runs locally — no API keys needed |

---

## 📸 Screenshots

### Detecting Joy
*"I just got promoted and I'm over the moon with happiness!"*

![Joy Detection](docs/screenshot_happy.png)

### Detecting Anger
*"I can't believe they lied to me. I'm absolutely furious right now."*

![Anger Detection](docs/screenshot_angry.png)

---

## 🚀 Quick Start

### Prerequisites
- **Python 3.10+**
- **ffmpeg** (for audio conversion)

### 1. Clone & Install

```bash
git clone <your-repo-url>
cd empathy-engine

# Create virtual environment
python -m venv .venv
source .venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

### 2. Install ffmpeg (if not already installed)

```bash
# macOS
brew install ffmpeg

# Ubuntu/Debian
sudo apt install ffmpeg

# Windows
# Download from https://ffmpeg.org/download.html
```

### 3. Set up environment

```bash
cp .env.example .env
```

For **offline mode**, you only need these two lines in `.env`:

```env
EMOTION_MODEL_NAME=j-hartmann/emotion-english-distilroberta-base
AUDIO_TEMP_DIR=/tmp/empathy_engine_audio
```

> **Note:** The emotion model (~300MB) downloads automatically on first run and is cached at `~/.cache/huggingface/`. After that, it works fully offline.

### 4. Run the server

```bash
uvicorn app.main:app --reload
```

### 5. Open the UI

Go to **[http://localhost:8000](http://localhost:8000)** in your browser.

That's it! Type any text, click **Speak**, and listen to the emotion-aware voice output.

---

## 🎯 How It Works

```
Text Input → Emotion Analysis → Prosody Mapping → TTS Generation → Audio Output
```

1. **Emotion Analysis**: The `distilroberta` model classifies text into one of 7 emotions with confidence scores
2. **Prosody Mapping**: Based on the emotion and confidence level, the engine computes:
   - **Speaking rate** (WPM) — faster for joy/anger, slower for sadness
   - **Pitch shift** (semitones) — higher for joy/surprise, lower for sadness/anger
   - **Volume** (dB) — louder for anger/joy, softer for sadness/fear
3. **TTS Generation**: The computed prosody is applied to the speech engine
4. **Audio Output**: Playable WAV audio delivered to the browser

### Emotion → Voice Behavior

| Emotion | Rate | Pitch | Volume |
|---|---|---|---|
| 😊 Joy | ↑ Faster | ↑ Higher | ↑ Louder |
| 😠 Anger | ↑↑ Fastest | ↑ Higher | ↑↑ Loudest |
| 😢 Sadness | ↓ Slower | ↓ Lower | ↓ Softer |
| 😨 Fear | ↑ Faster | ↓ Lower | ↓ Softer |
| 😲 Surprise | ↑ Faster | ↑↑ Highest | ↑ Louder |
| 🤢 Disgust | ↓ Slower | ↓ Lower | Normal |
| 😐 Neutral | Normal | Normal | Normal |

---

## 🔧 API Reference

### `POST /process`
Generate emotion-aware speech from text.

**Request:**
```json
{
  "text": "I am so happy today!",
  "voice_settings": {
    "backend": "pyttsx3",
    "output_format": "wav"
  }
}
```

**Response:** Audio file (WAV) with emotion metadata in headers:
- `X-Dominant-Emotion` — Detected emotion
- `X-Emotion-Confidence` — Confidence (0–1)
- `X-Rate-WPM` — Speaking rate
- `X-Pitch-ST` — Pitch shift in semitones
- `X-Volume-DB` — Volume in dB

### `POST /analyze`
Get emotion scores without audio generation.

**Request:**
```json
{
  "text": "I am so happy today!"
}
```

**Response:**
```json
{
  "dominant_emotion": "joy",
  "confidence": 0.961,
  "scores": {
    "joy": 0.961,
    "surprise": 0.028,
    "sadness": 0.006,
    "neutral": 0.003,
    "anger": 0.002,
    "fear": 0.000,
    "disgust": 0.000
  }
}
```

### `GET /health`
Health check endpoint.

---

## 📁 Project Structure

```
empathy-engine/
├── app/
│   ├── main.py                 # FastAPI app, routes, lifespan
│   ├── core/
│   │   └── config.py           # Settings & environment config
│   ├── models/
│   │   ├── schemas.py          # Pydantic request/response models
│   │   └── prosody.py          # Prosody data model
│   ├── services/
│   │   ├── emotion_analyzer.py # Transformer-based emotion detection
│   │   ├── prosody_mapper.py   # Emotion → prosody parameter mapping
│   │   ├── tts_service.py      # Orchestrates TTS pipeline
│   │   ├── tts_factory.py      # Backend selector
│   │   ├── audio_utils.py      # Audio format conversion
│   │   └── backends/
│   │       ├── base.py         # Abstract TTS backend
│   │       ├── pyttsx3_backend.py   # Offline TTS (macOS say + ffmpeg)
│   │       ├── elevenlabs_backend.py
│   │       └── google_backend.py
│   └── static/
│       ├── index.html          # Web UI
│       ├── style.css           # Styles
│       └── app.js              # Frontend logic
├── docs/                       # Screenshots
├── requirements.txt
├── .env.example
└── README.md
```

---

## 🔌 TTS Backends

### pyttsx3 (Default — Offline)
Works out of the box on macOS, Windows, and Linux. On macOS, uses the native `say` command for reliable output.

### ElevenLabs (Cloud)
High-quality neural TTS. Requires `ELEVENLABS_API_KEY` in `.env`.

### Google Cloud TTS (Cloud)
Google's WaveNet voices with SSML prosody support. Requires `GOOGLE_APPLICATION_CREDENTIALS` in `.env`.

---

## 📦 Requirements

```
fastapi>=0.115.0
uvicorn[standard]>=0.30.0
transformers>=4.44.0
torch>=2.3.0
pyttsx3>=2.90
pydub>=0.25.1
python-dotenv>=1.0.1
```

Optional (for cloud backends):
```
elevenlabs>=1.6.0
google-cloud-texttospeech>=2.17.2
```

---

## 📄 License

This project is provided as-is for educational and research purposes.
Project link -  https://github.com/aman99dex/Empathy-Engine
