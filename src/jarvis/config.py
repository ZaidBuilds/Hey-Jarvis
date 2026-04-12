import os

ASSISTANT_NAME = "jarvis"

# ============================================================
#  AI MODEL SETTINGS
# ============================================================

# AI Model to use:
#   "gemma4"   — Google Gemma 4 via Ollama (local, free) ← DEFAULT
#   "gemma4_cloud" — Google Gemma 4 via Google AI Studio (cloud, free tier)
#   "ollama"   — Any Ollama model (local, free)
#   "gemini"   — Google Gemini via Google AI Studio (cloud, free tier)
AI_MODEL = os.getenv("JARVIS_AI_MODEL", "gemma4").strip() or "gemma4"

# ---- Ollama (LOCAL — 100% Free, No API Key) ----
OLLAMA_URL = "http://localhost:11434"

# Preferred local model (matches installed gemma2:2b)
OLLAMA_MODEL = os.getenv("JARVIS_OLLAMA_MODEL", "gemma2:2b").strip() or "gemma2:2b"

# ---- Google AI Studio API (Cloud — FREE tier) ----
# Works with both Gemini and Gemma 4 models.
# Get your free key at: https://aistudio.google.com/apikey
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
GOOGLE_AI_API_KEY = os.getenv("GOOGLE_AI_API_KEY", "") or GEMINI_API_KEY

# Gemma 4 cloud model (via Google AI Studio free tier)
GEMMA4_CLOUD_MODEL = os.getenv("JARVIS_GEMMA4_MODEL", "gemma-4-27b-it").strip() or "gemma-4-27b-it"

# Legacy key (kept for backward compatibility)
LLM_KEY = os.getenv("LLM_KEY", "")

# Legacy Groq key — deprecated, kept to avoid import errors
GROQ_API_KEY = ""
GROQ_MODEL = ""

# ============================================================
#  SETTINGS
# ============================================================

# Set to False to skip face authentication during development
FACE_AUTH_ENABLED = False

# Set to False to disable wake word detection
WAKEWORD_ENABLED = False

# ============================================================
#  OWNER IDENTITY
# ============================================================
OWNER_NAME = "Zaid"

# OWNER_AUTH_MODE controls how Jarvis verifies it's you:
#   "none"  — No authentication (development mode)
#   "face"  — Face recognition required at startup
#   "voice" — Voice recognition (future)
#   "both"  — Face + Voice (maximum security)
OWNER_AUTH_MODE = os.getenv("JARVIS_AUTH_MODE", "none").strip().lower()

# ============================================================
#  VISION & SECURITY
# ============================================================
# Enable camera-based object detection ("what do you see?")
VISION_ENABLED = True

# Enable security monitoring mode (scans for intruders)
SECURITY_ENABLED = True

# Save snapshot photos when security detects a person
SECURITY_SAVE_SNAPSHOTS = True

# Directory to save security snapshots
SECURITY_SNAPSHOT_DIR = os.path.join("data", "security_snapshots")

# ============================================================
#  OFFLINE VOICE (Level-up)
# ============================================================
#
# VOICE_MODE:
# - "ui": wake word triggers the browser mic (Web Speech API)
# - "offline": wake word triggers local mic + offline STT (Vosk/Whisper) in Python
VOICE_MODE = os.getenv("JARVIS_VOICE_MODE", "ui").strip().lower()

# How long to listen after wake word (offline mode)
OFFLINE_LISTEN_SECONDS = int(os.getenv("JARVIS_OFFLINE_LISTEN_SECONDS", "8"))

# ============================================================
#  LOCAL API SECURITY (Level-up)
# ============================================================
# If set, clients must send header: X-Jarvis-Token: <token>
LOCAL_API_TOKEN = os.getenv("JARVIS_LOCAL_API_TOKEN", "").strip()
LOCAL_API_HOST = os.getenv("JARVIS_LOCAL_API_HOST", "127.0.0.1").strip() or "127.0.0.1"
LOCAL_API_PORT = int((os.getenv("JARVIS_LOCAL_API_PORT", "8123").strip() or "8123"))
LOCAL_API_REQUIRE_AUTH = os.getenv("JARVIS_LOCAL_API_REQUIRE_AUTH", "").strip().lower() in {"1", "true", "yes", "on"}
TRUSTED_NETWORKS = tuple(
    item.strip()
    for item in os.getenv("JARVIS_TRUSTED_NETWORKS", "").split(",")
    if item.strip()
)

# ============================================================
#  SERVICE / PERMISSIONS
# ============================================================
SERVICE_MODE = os.getenv("JARVIS_SERVICE_MODE", "").strip().lower() in {"1", "true", "yes", "on"}

# In offline-first mode, keep network disabled by default
ALLOW_NETWORK = os.getenv("JARVIS_ALLOW_NETWORK", "").strip().lower() in {"1", "true", "yes", "on"}

# Remote/local API clients do not get desktop mutation powers by default.
ALLOW_REMOTE_CONTROL = os.getenv("JARVIS_ALLOW_REMOTE_CONTROL", "").strip().lower() in {"1", "true", "yes", "on"}

# ============================================================
#  AGENTIC OPERATOR
# ============================================================
OPERATOR_ENABLED = os.getenv("JARVIS_OPERATOR_ENABLED", "true").strip().lower() in {"1", "true", "yes", "on"}
OPERATOR_MAX_PARALLEL_CHILDREN = int(os.getenv("JARVIS_OPERATOR_MAX_PARALLEL_CHILDREN", "3").strip() or "3")
OPERATOR_API_HOST = os.getenv("JARVIS_OPERATOR_API_HOST", LOCAL_API_HOST).strip() or LOCAL_API_HOST
OPERATOR_API_PORT = int((os.getenv("JARVIS_OPERATOR_API_PORT", "8181").strip() or "8181"))
OPERATOR_BROWSER_PROFILE_DIR = os.getenv(
    "JARVIS_OPERATOR_BROWSER_PROFILE_DIR",
    os.path.join("data", "operator", "browser-profile", "default"),
).strip() or os.path.join("data", "operator", "browser-profile", "default")
OPERATOR_BROWSER_HEADLESS = os.getenv("JARVIS_OPERATOR_BROWSER_HEADLESS", "true").strip().lower() in {
    "1",
    "true",
    "yes",
    "on",
}

# ============================================================
#  SMART TOOLS — Projects directory for AI-generated code
# ============================================================
PROJECTS_DIR = os.getenv("JARVIS_PROJECTS_DIR", r"D:\zaidsystem\02_Coding\Projects").strip()
