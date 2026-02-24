// ── Constants ────────────────────────────────────────────────
const EMOTION_COLORS = {
    joy: '#facc15',
    anger: '#ef4444',
    sadness: '#60a5fa',
    fear: '#a78bfa',
    surprise: '#f97316',
    disgust: '#22c55e',
    neutral: '#94a3b8',
};

const EMOTION_EMOJIS = {
    joy: '😊',
    anger: '😠',
    sadness: '😢',
    fear: '😨',
    surprise: '😲',
    disgust: '🤢',
    neutral: '😐',
};

// ── DOM Elements ────────────────────────────────────────────
const textInput = document.getElementById('text-input');
const charCount = document.getElementById('char-count');
const speakBtn = document.getElementById('speak-btn');
const resultsSection = document.getElementById('results');
const emotionEmoji = document.getElementById('emotion-emoji');
const emotionName = document.getElementById('emotion-name');
const emotionConf = document.getElementById('emotion-confidence');
const emotionBars = document.getElementById('emotion-bars');
const prosodyRate = document.getElementById('prosody-rate');
const prosodyPitch = document.getElementById('prosody-pitch');
const prosodyVolume = document.getElementById('prosody-volume');
const audioPlayer = document.getElementById('audio-player');
const downloadLink = document.getElementById('download-link');
const errorToast = document.getElementById('error-toast');
const errorMessage = document.getElementById('error-message');

// ── Character counter ───────────────────────────────────────
textInput.addEventListener('input', () => {
    charCount.textContent = textInput.value.length;
});

// ── Speak handler ───────────────────────────────────────────
speakBtn.addEventListener('click', handleSpeak);
textInput.addEventListener('keydown', (e) => {
    if ((e.metaKey || e.ctrlKey) && e.key === 'Enter') handleSpeak();
});

async function handleSpeak() {
    const text = textInput.value.trim();
    if (!text) {
        showError('Please type something first.');
        return;
    }

    setLoading(true);
    hideError();

    try {
        const response = await fetch('/process', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                text,
                voice_settings: {
                    backend: 'pyttsx3',
                    output_format: 'wav',
                },
            }),
        });

        if (!response.ok) {
            const err = await response.json().catch(() => ({}));
            throw new Error(err.detail || `Server error (${response.status})`);
        }

        // Read emotion metadata from headers
        const emotion = response.headers.get('X-Dominant-Emotion') || 'neutral';
        const confidence = parseFloat(response.headers.get('X-Emotion-Confidence') || '0');
        const rateWPM = parseInt(response.headers.get('X-Rate-WPM') || '170', 10);
        const pitchST = parseFloat(response.headers.get('X-Pitch-ST') || '0');
        const volumeDB = parseFloat(response.headers.get('X-Volume-DB') || '0');

        // Get audio blob
        const audioBlob = await response.blob();
        const audioUrl = URL.createObjectURL(audioBlob);

        // Update UI
        updateEmotion(emotion, confidence);
        updateProsody(rateWPM, pitchST, volumeDB);
        updateAudioPlayer(audioUrl);

        // Fetch full emotion scores from dedicated endpoint
        fetchEmotionScores(text);

        // Show results
        resultsSection.hidden = false;

        // Auto-play once audio is ready
        audioPlayer.addEventListener('canplay', function onCanPlay() {
            audioPlayer.removeEventListener('canplay', onCanPlay);
            audioPlayer.play().catch(() => { });
        });

    } catch (err) {
        showError(err.message);
    } finally {
        setLoading(false);
    }
}

// ── Fetch full emotion breakdown ────────────────────────────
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
    } catch {
        // Silently fail — the main cards still show the dominant emotion
    }
}

// ── UI Update Helpers ───────────────────────────────────────
function updateEmotion(emotion, confidence) {
    emotionEmoji.textContent = EMOTION_EMOJIS[emotion] || '😐';
    emotionName.textContent = emotion;
    emotionConf.textContent = `${(confidence * 100).toFixed(1)}% confidence`;

    // Set gradient on emotion-name
    const color = EMOTION_COLORS[emotion] || EMOTION_COLORS.neutral;
    emotionName.style.color = color;
}

function renderEmotionBars(scores) {
    // Sort by score descending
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
      </div>
    `;
    }).join('');
}

function updateProsody(rate, pitch, volume) {
    prosodyRate.textContent = `${rate} WPM`;
    prosodyPitch.textContent = `${pitch >= 0 ? '+' : ''}${pitch.toFixed(2)} st`;
    prosodyVolume.textContent = `${volume >= 0 ? '+' : ''}${volume.toFixed(2)} dB`;
}

function updateAudioPlayer(url) {
    // Revoke old blob URL
    if (audioPlayer.src && audioPlayer.src.startsWith('blob:')) {
        URL.revokeObjectURL(audioPlayer.src);
    }
    audioPlayer.src = url;
    downloadLink.href = url;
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
