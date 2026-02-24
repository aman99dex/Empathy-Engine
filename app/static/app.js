// ── Constants ────────────────────────────────────────────────
const EMOTION_COLORS = {
    joy: '#facc15', anger: '#ef4444', sadness: '#60a5fa',
    fear: '#a78bfa', surprise: '#f97316', disgust: '#22c55e', neutral: '#94a3b8',
};

const EMOTION_EMOJIS = {
    joy: '😊', anger: '😠', sadness: '😢',
    fear: '😨', surprise: '😲', disgust: '🤢', neutral: '😐',
};

// ── DOM Elements ────────────────────────────────────────────
const $ = (id) => document.getElementById(id);
const textInput = $('text-input');
const charCount = $('char-count');
const speakBtn = $('speak-btn');
const resultsEl = $('results');
const emotionEmoji = $('emotion-emoji');
const emotionName = $('emotion-name');
const emotionConf = $('emotion-confidence');
const emotionBars = $('emotion-bars');
const prosodyRate = $('prosody-rate');
const prosodyPitch = $('prosody-pitch');
const prosodyVolume = $('prosody-volume');
const rateProgress = $('rate-progress');
const audioPlayer = $('audio-player');
const downloadLink = $('download-link');
const errorToast = $('error-toast');
const errorMessage = $('error-message');
const playBtn = $('play-btn');
const playIcon = $('play-icon');
const pauseIcon = $('pause-icon');
const seekBar = $('seek-bar');
const audioCurrent = $('audio-current');
const audioDuration = $('audio-duration');
const waveCanvas = $('waveform-canvas');
const waveCtx = waveCanvas.getContext('2d');

// ── Resize canvas ───────────────────────────────────────────
function resizeCanvas() {
    const rect = waveCanvas.parentElement.getBoundingClientRect();
    waveCanvas.width = rect.width - 32;  // account for padding
    waveCanvas.height = 60;
}
resizeCanvas();
window.addEventListener('resize', resizeCanvas);

// ── Character counter ───────────────────────────────────────
textInput.addEventListener('input', () => {
    charCount.textContent = textInput.value.length;
});

// ── Preset buttons ──────────────────────────────────────────
document.querySelectorAll('.preset-btn').forEach(btn => {
    btn.addEventListener('click', () => {
        textInput.value = btn.dataset.text;
        charCount.textContent = textInput.value.length;
        textInput.focus();
        // Auto-speak
        handleSpeak();
    });
});

// ── Speak handler ───────────────────────────────────────────
speakBtn.addEventListener('click', handleSpeak);
textInput.addEventListener('keydown', (e) => {
    if ((e.metaKey || e.ctrlKey) && e.key === 'Enter') handleSpeak();
});

let audioContext = null;
let audioBuffer = null;

async function handleSpeak() {
    const text = textInput.value.trim();
    if (!text) return showError('Please type something first.');

    setLoading(true);
    hideError();

    try {
        const response = await fetch('/process', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                text,
                voice_settings: { backend: 'pyttsx3', output_format: 'wav' },
            }),
        });

        if (!response.ok) {
            const err = await response.json().catch(() => ({}));
            throw new Error(err.detail || `Server error (${response.status})`);
        }

        // Read metadata from headers
        const emotion = response.headers.get('X-Dominant-Emotion') || 'neutral';
        const confidence = parseFloat(response.headers.get('X-Emotion-Confidence') || '0');
        const rateWPM = parseInt(response.headers.get('X-Rate-WPM') || '170', 10);
        const pitchST = parseFloat(response.headers.get('X-Pitch-ST') || '0');
        const volumeDB = parseFloat(response.headers.get('X-Volume-DB') || '0');

        // Get audio
        const audioBlob = await response.blob();
        const audioUrl = URL.createObjectURL(audioBlob);

        // Decode audio for waveform
        try {
            if (!audioContext) audioContext = new AudioContext();
            const arrayBuffer = await audioBlob.arrayBuffer();
            audioBuffer = await audioContext.decodeAudioData(arrayBuffer);
            drawWaveform(audioBuffer);
        } catch { /* waveform is optional */ }

        // Update UI
        updateEmotion(emotion, confidence);
        updateProsody(rateWPM, pitchST, volumeDB);
        updateAudioPlayer(audioUrl);
        fetchEmotionScores(text);

        // Show results with animation
        resultsEl.hidden = false;
        resultsEl.style.animation = 'none';
        resultsEl.offsetHeight; // trigger reflow
        resultsEl.style.animation = '';

        // Auto-play
        audioPlayer.addEventListener('canplay', function onReady() {
            audioPlayer.removeEventListener('canplay', onReady);
            audioPlayer.play().catch(() => { });
        });

    } catch (err) {
        showError(err.message);
    } finally {
        setLoading(false);
    }
}

// ── Fetch emotion breakdown ─────────────────────────────────
async function fetchEmotionScores(text) {
    try {
        const res = await fetch('/analyze', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ text }),
        });
        if (res.ok) {
            const data = await res.json();
            renderEmotionBars(data.scores);
        }
    } catch { /* silent */ }
}

// ── Waveform Drawing ────────────────────────────────────────
function drawWaveform(buffer, playbackPct = 0) {
    const data = buffer.getChannelData(0);
    const w = waveCanvas.width;
    const h = waveCanvas.height;
    const barWidth = 3;
    const gap = 2;
    const step = barWidth + gap;
    const numBars = Math.floor(w / step);
    const samplesPerBar = Math.floor(data.length / numBars);

    waveCtx.clearRect(0, 0, w, h);

    for (let i = 0; i < numBars; i++) {
        let sum = 0;
        const start = i * samplesPerBar;
        for (let j = start; j < start + samplesPerBar && j < data.length; j++) {
            sum += Math.abs(data[j]);
        }
        const avg = sum / samplesPerBar;
        const barH = Math.max(3, avg * h * 2.5);
        const x = i * step;
        const y = (h - barH) / 2;

        const pct = i / numBars;
        if (pct <= playbackPct) {
            const gradient = waveCtx.createLinearGradient(x, y, x, y + barH);
            gradient.addColorStop(0, '#a78bfa');
            gradient.addColorStop(1, '#ec4899');
            waveCtx.fillStyle = gradient;
        } else {
            waveCtx.fillStyle = 'rgba(255, 255, 255, 0.12)';
        }

        waveCtx.beginPath();
        waveCtx.roundRect(x, y, barWidth, barH, 2);
        waveCtx.fill();
    }
}

// ── UI Update Helpers ───────────────────────────────────────
function updateEmotion(emotion, confidence) {
    emotionEmoji.textContent = EMOTION_EMOJIS[emotion] || '😐';
    emotionEmoji.style.animation = 'none';
    emotionEmoji.offsetHeight;
    emotionEmoji.style.animation = '';

    emotionName.textContent = emotion;
    emotionConf.textContent = `${(confidence * 100).toFixed(1)}% confidence`;
    emotionName.style.color = EMOTION_COLORS[emotion] || EMOTION_COLORS.neutral;
}

function renderEmotionBars(scores) {
    const sorted = Object.entries(scores).sort((a, b) => b[1] - a[1]);
    emotionBars.innerHTML = sorted.map(([label, score]) => {
        const pct = (score * 100).toFixed(1);
        const color = EMOTION_COLORS[label] || EMOTION_COLORS.neutral;
        return `
      <div class="emotion-bar-row">
        <span class="emotion-bar-label">${label}</span>
        <div class="emotion-bar-track">
          <div class="emotion-bar-fill" style="width: ${pct}%; background: ${color};"></div>
        </div>
        <span class="emotion-bar-value">${pct}%</span>
      </div>`;
    }).join('');
}

function updateProsody(rate, pitch, volume) {
    prosodyRate.textContent = rate;

    // Update ring progress (80-320 WPM range mapped to circle)
    const circumference = 2 * Math.PI * 34; // r=34
    const pct = Math.min(1, Math.max(0, (rate - 80) / (320 - 80)));
    const offset = circumference * (1 - pct);
    rateProgress.style.strokeDashoffset = offset;

    prosodyPitch.textContent = `${pitch >= 0 ? '+' : ''}${pitch.toFixed(2)}`;
    prosodyVolume.textContent = `${volume >= 0 ? '+' : ''}${volume.toFixed(2)}`;
}

function updateAudioPlayer(url) {
    if (audioPlayer.src && audioPlayer.src.startsWith('blob:')) {
        URL.revokeObjectURL(audioPlayer.src);
    }
    audioPlayer.src = url;
    downloadLink.href = url;
    seekBar.value = 0;
    updatePlayIcon(false);
}

// ── Custom Audio Player ─────────────────────────────────────
function formatTime(s) {
    if (!s || isNaN(s)) return '0:00';
    const m = Math.floor(s / 60);
    const sec = Math.floor(s % 60);
    return `${m}:${sec.toString().padStart(2, '0')}`;
}

playBtn.addEventListener('click', () => {
    if (audioPlayer.paused) {
        audioPlayer.play().catch(() => { });
    } else {
        audioPlayer.pause();
    }
});

audioPlayer.addEventListener('play', () => updatePlayIcon(true));
audioPlayer.addEventListener('pause', () => updatePlayIcon(false));
audioPlayer.addEventListener('ended', () => updatePlayIcon(false));

audioPlayer.addEventListener('loadedmetadata', () => {
    audioDuration.textContent = formatTime(audioPlayer.duration);
});

audioPlayer.addEventListener('timeupdate', () => {
    if (audioPlayer.duration) {
        const pct = (audioPlayer.currentTime / audioPlayer.duration) * 100;
        seekBar.value = pct;
        audioCurrent.textContent = formatTime(audioPlayer.currentTime);

        // Update waveform progress
        if (audioBuffer) {
            drawWaveform(audioBuffer, audioPlayer.currentTime / audioPlayer.duration);
        }
    }
});

seekBar.addEventListener('input', () => {
    if (audioPlayer.duration) {
        audioPlayer.currentTime = (seekBar.value / 100) * audioPlayer.duration;
    }
});

function updatePlayIcon(playing) {
    playIcon.hidden = playing;
    pauseIcon.hidden = !playing;
}

// ── Loading state ───────────────────────────────────────────
function setLoading(on) {
    speakBtn.disabled = on;
    speakBtn.classList.toggle('loading', on);
}

// ── Error toast ─────────────────────────────────────────────
let errorTimer;
function showError(msg) {
    errorMessage.textContent = msg;
    errorToast.hidden = false;
    clearTimeout(errorTimer);
    errorTimer = setTimeout(() => { errorToast.hidden = true; }, 5000);
}

function hideError() {
    errorToast.hidden = true;
    clearTimeout(errorTimer);
}
