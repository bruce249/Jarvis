"""
Jarvis — Central Configuration
"""
import os
from pathlib import Path

# ──────────────────────────────────────────────
# Paths
# ──────────────────────────────────────────────
BASE_DIR = Path(__file__).resolve().parent
MODEL_CACHE_DIR = BASE_DIR / "models"
LOG_DIR = BASE_DIR / "logs"
MODEL_CACHE_DIR.mkdir(exist_ok=True)
LOG_DIR.mkdir(exist_ok=True)

# ──────────────────────────────────────────────
# NVIDIA NIM Cloud
# ──────────────────────────────────────────────
NVIDIA_API_KEY = os.getenv("NVIDIA_API_KEY", "YOUR_NVIDIA_API_KEY_HERE")
NVIDIA_BASE_URL = "https://integrate.api.nvidia.com/v1"
NVIDIA_DEFAULT_MODEL = "meta/llama-3.1-70b-instruct"

# ──────────────────────────────────────────────
# Ollama (local command router)
# ──────────────────────────────────────────────
OLLAMA_BASE_URL = "http://localhost:11434"
ROUTER_MODEL = "qwen2:1.5b"

# ──────────────────────────────────────────────
# Hotkeys  (simultaneous key press)
# ──────────────────────────────────────────────
HOTKEY_VOICE = "/ + ]"        # activate voice mode
HOTKEY_CHAT  = "/ + '"        # toggle chat window

# ──────────────────────────────────────────────
# Audio / Voice
# ──────────────────────────────────────────────
AUDIO_SAMPLE_RATE = 16_000        # 16 kHz for Silero VAD & Whisper
AUDIO_CHANNELS = 1                # mono
AUDIO_CHUNK_SAMPLES = 512         # ~32 ms at 16 kHz
SILENCE_TIMEOUT_SEC = 10          # stop after this many seconds of silence
VAD_THRESHOLD = 0.5               # Silero probability threshold

# ──────────────────────────────────────────────
# Whisper STT
# ──────────────────────────────────────────────
WHISPER_MODEL_SIZE = "small"      # tiny | base | small | medium | large

# ──────────────────────────────────────────────
# Document Reader
# ──────────────────────────────────────────────
DOC_CHUNK_MAX_CHARS = 3000        # characters per chunk sent to cloud
DOC_CHUNK_OVERLAP = 200           # overlap between consecutive chunks

# ──────────────────────────────────────────────
# Command categories (enum-like)
# ──────────────────────────────────────────────
CATEGORIES = [
    "SYSTEM_COMMAND",
    "FILE_OPERATION",
    "APP_CONTROL",
    "CLOUD_QUERY",
    "DOCUMENT_QUERY",
    "AUTOMATION_TASK",
]
