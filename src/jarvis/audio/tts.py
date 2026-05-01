"""
==========================================================================
  JARVIS TTS ENGINE (Text-to-Speech)
  ──────────────────────────────────
  This module handles converting text → spoken audio in real-time.

  HOW IT WORKS:
  ─────────────
  1. Use Microsoft Edge TTS for a free neural voice when available.
  2. Keep the default voice neutral and easy to listen to.
  3. Generate a temporary MP3 file, play it, and clean it up.
  4. Fall back to pyttsx3 if Edge TTS is unavailable.
==========================================================================
"""

import asyncio
import ctypes
import os
import sys
import tempfile
import threading
import time
from jarvis.core import state

try:
    import edge_tts
except ImportError:
    edge_tts = None

try:
    import pyttsx3
except ImportError:
    pyttsx3 = None

# ─────────────────────────────────────────────
#  DEFAULT VOICE CONFIGURATION
# ─────────────────────────────────────────────
VOICE = os.getenv("JARVIS_TTS_VOICE", "en-US-GuyNeural").strip() or "en-US-GuyNeural"
RATE = os.getenv("JARVIS_TTS_RATE", "+0%").strip() or "+0%"
PITCH = os.getenv("JARVIS_TTS_PITCH", "+0Hz").strip() or "+0Hz"
VOLUME = os.getenv("JARVIS_TTS_VOLUME", "+0%").strip() or "+0%"

# Temp directory for audio files
TEMP_DIR = os.path.join(tempfile.gettempdir(), "jarvis_tts")
os.makedirs(TEMP_DIR, exist_ok=True)

_SPEECH_LOCK = threading.RLock()
_ACTIVE_ALIAS = None
_ACTIVE_GENERATION = 0
_ACTIVE_ENGINE = None
_PYTTSX3_ENGINE = None


def get_tts_capabilities():
    preferred = None
    if edge_tts is not None:
        preferred = "edge_tts"
    elif pyttsx3 is not None:
        preferred = "pyttsx3"

    return {
        "edge_tts_available": edge_tts is not None,
        "pyttsx3_available": pyttsx3 is not None,
        "backend_tts_available": preferred is not None,
        "preferred_tts_backend": preferred,
    }


# ─────────────────────────────────────────────
#  WINDOWS MCI AUDIO PLAYER (no extra packages)
# ─────────────────────────────────────────────
def _play_audio(filepath, generation=None):
    """Play an MP3 file using Windows native MCI (Media Control Interface).
    This works on any Python version, no extra packages needed."""
    if sys.platform != "win32" or not hasattr(ctypes, "windll"):
        raise RuntimeError("Native audio playback is only supported on Windows.")

    filepath = os.path.abspath(filepath)

    # Use a unique alias so multiple plays don't conflict
    alias = f"jarvis_{int(time.time() * 1000)}"

    winmm = ctypes.windll.winmm
    buf = ctypes.create_unicode_buffer(256)

    # Open the file
    err = winmm.mciSendStringW(f'open "{filepath}" type mpegvideo alias {alias}', buf, 256, 0)
    if err:
        raise RuntimeError(f"MCI open failed (error {err})")

    if generation is None:
        with _SPEECH_LOCK:
            generation = _ACTIVE_GENERATION

    try:
        with _SPEECH_LOCK:
            global _ACTIVE_ALIAS
            _ACTIVE_ALIAS = alias

        err = winmm.mciSendStringW(f"play {alias}", buf, 256, 0)
        if err:
            raise RuntimeError(f"MCI play failed (error {err})")

        while True:
            with _SPEECH_LOCK:
                interrupted = generation != _ACTIVE_GENERATION

            if interrupted:
                winmm.mciSendStringW(f"stop {alias}", buf, 256, 0)
                return False

            status_buf = ctypes.create_unicode_buffer(256)
            winmm.mciSendStringW(f"status {alias} mode", status_buf, 256, 0)
            mode = status_buf.value.strip().lower()
            if mode not in {"playing", "paused", "seeking", "open", "not ready"}:
                break
            time.sleep(0.05)
        return True
    finally:
        # Always close
        winmm.mciSendStringW(f"close {alias}", buf, 256, 0)
        with _SPEECH_LOCK:
            if _ACTIVE_ALIAS == alias:
                _ACTIVE_ALIAS = None


def interrupt_speech(reason="manual"):
    """Stop any active speech so a fresh turn can take over."""
    del reason  # reserved for future telemetry

    alias = None
    engine = None
    with _SPEECH_LOCK:
        global _ACTIVE_GENERATION, _ACTIVE_ALIAS, _ACTIVE_ENGINE
        _ACTIVE_GENERATION += 1
        alias = _ACTIVE_ALIAS
        engine = _ACTIVE_ENGINE
        _ACTIVE_ALIAS = None
        _ACTIVE_ENGINE = None

    state.is_speaking = False

    if engine is not None:
        try:
            engine.stop()
        except Exception:
            pass

    if alias and sys.platform == "win32" and hasattr(ctypes, "windll"):
        winmm = ctypes.windll.winmm
        buf = ctypes.create_unicode_buffer(256)
        try:
            winmm.mciSendStringW(f"stop {alias}", buf, 256, 0)
        except Exception:
            pass
        try:
            winmm.mciSendStringW(f"close {alias}", buf, 256, 0)
        except Exception:
            pass
    return True


# ─────────────────────────────────────────────
#  MAIN SPEAK FUNCTION
# ─────────────────────────────────────────────
def speak(text):
    """
    Convert text to speech and play it using the configured Jarvis voice.
    """
    text = str(text).strip()
    if not text:
        return
    
    print(f"[JARVIS] Speaking: {text[:80]}{'...' if len(text) > 80 else ''}")
    
    with _SPEECH_LOCK:
        global _ACTIVE_GENERATION
        _ACTIVE_GENERATION += 1
        generation = _ACTIVE_GENERATION

    try:
        state.is_speaking = True
        if edge_tts is None:
            raise RuntimeError("edge_tts is not installed")
        asyncio.run(_edge_tts_speak(text, generation))
    except Exception as e:
        with _SPEECH_LOCK:
            if generation != _ACTIVE_GENERATION:
                return
        print(f"⚠️  Voice generation failed: {e}")
        _pyttsx3_fallback(text, generation)
    finally:
        with _SPEECH_LOCK:
            if generation == _ACTIVE_GENERATION:
                state.is_speaking = False


# ─────────────────────────────────────────────
#  EDGE TTS (Primary real-time voice)
# ─────────────────────────────────────────────
async def _edge_tts_speak(text, generation):
    if edge_tts is None:
        raise RuntimeError("edge_tts is not installed")

    filename = os.path.join(TEMP_DIR, f"jarvis_{int(time.time() * 1000)}.mp3")

    try:
        # Create the TTS communicator with the configured Jarvis settings
        communicate = edge_tts.Communicate(
            text=text,
            voice=VOICE,
            rate=RATE,
            volume=VOLUME,
            pitch=PITCH
        )

        await communicate.save(filename)
        with _SPEECH_LOCK:
            if generation != _ACTIVE_GENERATION:
                return False
        return _play_audio(filename, generation)
    finally:
        try:
            if os.path.exists(filename):
                os.remove(filename)
        except:
            pass 


# ─────────────────────────────────────────────
#  OFFLINE FALLBACK
# ─────────────────────────────────────────────
def _pyttsx3_fallback(text, generation):
    """
    Offline TTS fallback using pyttsx3.
    """
    # Performance Optimization: Lazy initialization of pyttsx3 engine
    # Re-initializing pyttsx3 inside `speak()` causes a severe performance bottleneck
    # (loading drivers/COM objects). We instantiate it only once and reuse it.
    # Note: Using pythoncom.CoInitialize() may be needed if called from multiple threads on Windows,
    # but _SPEECH_LOCK ensures thread safety here.
    global _PYTTSX3_ENGINE
    if pyttsx3 is None:
        print("❌ Fallback failed: pyttsx3 is not installed.")
        return

    try:
        # Import pythoncom specifically to ensure thread safety for COM objects on Windows
        if sys.platform == "win32":
            import pythoncom
            pythoncom.CoInitialize()
    except ImportError:
        pass

    try:
        with _SPEECH_LOCK:
            if _PYTTSX3_ENGINE is None:
                _PYTTSX3_ENGINE = pyttsx3.init('sapi5')
                voices = _PYTTSX3_ENGINE.getProperty('voices')
                if voices:
                    _PYTTSX3_ENGINE.setProperty('voice', voices[0].id)
                _PYTTSX3_ENGINE.setProperty('rate', 140) # slower fallback

            global _ACTIVE_ENGINE
            if generation != _ACTIVE_GENERATION:
                return
            _ACTIVE_ENGINE = _PYTTSX3_ENGINE

        # On Windows SAPI we can't easily change pitch through pyttsx3 without XML,
        # so this is just a standard offline voice fallback.
        _PYTTSX3_ENGINE.say(text)
        _PYTTSX3_ENGINE.runAndWait()
    except Exception as e:
        print(f"❌ Fallback failed: {e}")
    finally:
        with _SPEECH_LOCK:
            if _ACTIVE_ENGINE is _PYTTSX3_ENGINE:
                _ACTIVE_ENGINE = None

if __name__ == "__main__":
    print("Testing Jarvis Voice...")
    speak("Jarvis voice test.")
    print("Test complete.")
