"""
==========================================================================
  JARVIS STT ENGINE (Speech-to-Text)
  ──────────────────────────────────
  This module handles converting speech → text.
==========================================================================
"""

import os
import tempfile
import wave
import json
import queue
import time as _time
from jarvis.services import ui_bridge

try:
    import numpy as np
    NUMPY_AVAILABLE = True
except ImportError:
    np = None
    NUMPY_AVAILABLE = False

# Offline STT alternative (Vosk + sounddevice)
try:
    import sounddevice as sd
    from vosk import Model as VoskModel, KaldiRecognizer as VoskRecognizer
    VOSK_AVAILABLE = True
except Exception:
    VOSK_AVAILABLE = False

# Try to import Whisper (optional dependency)
try:
    import whisper
    WHISPER_AVAILABLE = True
except ImportError:
    WHISPER_AVAILABLE = False

# Try to import pyaudio for microphone access
try:
    import pyaudio
    PYAUDIO_AVAILABLE = True
except ImportError:
    PYAUDIO_AVAILABLE = False

# ─────────────────────────────────────────────
#  CONFIGURATION
# ─────────────────────────────────────────────
WHISPER_MODEL = "base"
SAMPLE_RATE = 16000
CHUNK_SIZE = 1024
CHANNELS = 1
FORMAT = pyaudio.paInt16 if PYAUDIO_AVAILABLE else None

VOSK_MODEL_PATH = os.path.join("data", "models")
_vosk_model = None

def _load_vosk_model():
    global _vosk_model
    if not VOSK_AVAILABLE:
        return None
    if _vosk_model is not None:
        return _vosk_model
    if not os.path.exists(VOSK_MODEL_PATH):
        return None
    try:
        _vosk_model = VoskModel(VOSK_MODEL_PATH)
        return _vosk_model
    except Exception:
        return None

def transcribe_microphone_vosk(timeout_s=8):
    """
    Offline microphone transcription using Vosk + sounddevice.
    Optimized for high-speed real-time UI updates.
    """
    model = _load_vosk_model()
    if not model:
        print("[STT] Vosk model not found.")
        return None

    q = queue.Queue()
    rec = VoskRecognizer(model, SAMPLE_RATE)

    def _callback(indata, frames, time_info, status):
        q.put(bytes(indata))

    text_parts = []
    print("[STT] Listening (Vosk)...")
    try:
        # Inform UI we are listening to start animations
        ui_bridge.trigger_mic()
        
        with sd.RawInputStream(
            samplerate=SAMPLE_RATE,
            blocksize=2000, # Further reduced for faster partials (0.125s)
            dtype="int16",
            channels=1,
            callback=_callback,
        ):
            start = _time.time()
            while _time.time() - start < float(timeout_s):
                try:
                    data = q.get(timeout=0.1)
                except queue.Empty:
                    continue

                if rec.AcceptWaveform(data):
                    res = json.loads(rec.Result() or "{}")
                    t = (res.get("text") or "").strip()
                    if t:
                        text_parts.append(t)
                        # Finalize this segment in UI
                        ui_bridge.sender_text(t, is_streaming=False)
                        break
                else:
                    # Capture partial results for real-time appearance
                    res = json.loads(rec.PartialResult() or "{}")
                    partial = (res.get("partial") or "").strip()
                    if partial:
                        # Log to console for debugging
                        print(f"[STT] Partial: {partial}")
                        ui_bridge.sender_text(partial, is_streaming=True)
    except Exception as e:
        print(f"[STT] Stream error: {e}")

    # Process any remaining audio
    try:
        final = json.loads(rec.FinalResult() or "{}")
        t = (final.get("text") or "").strip()
        if t:
            text_parts.append(t)
            ui_bridge.sender_text(t, is_streaming=False)
    except Exception:
        pass

    full = " ".join([p for p in text_parts if p]).strip()
    return full or None

# --- Whisper Fallbacks ---
_whisper_model = None
def _load_whisper_model():
    global _whisper_model
    if not WHISPER_AVAILABLE: return None
    if _whisper_model is None:
        try: _whisper_model = whisper.load_model(WHISPER_MODEL)
        except: return None
    return _whisper_model

def transcribe_audio_file(audio_file_path):
    if not NUMPY_AVAILABLE or not WHISPER_AVAILABLE: return None
    model = _load_whisper_model()
    if not model: return None
    try:
        result = model.transcribe(audio_file_path, language="en", task="transcribe", fp16=False)
        return result["text"].strip()
    except: return None

def record_audio(duration=5, output_file=None):
    if not PYAUDIO_AVAILABLE: return None
    if output_file is None:
        output_file = os.path.join(tempfile.gettempdir(), f"jarvis_rec_{int(_time.time())}.wav")
    try:
        audio = pyaudio.PyAudio()
        stream = audio.open(format=FORMAT, channels=CHANNELS, rate=SAMPLE_RATE, input=True, frames_per_buffer=CHUNK_SIZE)
        frames = [stream.read(CHUNK_SIZE) for _ in range(0, int(SAMPLE_RATE / CHUNK_SIZE * duration))]
        stream.stop_stream(); stream.close(); audio.terminate()
        wf = wave.open(output_file, 'wb')
        wf.setnchannels(CHANNELS); wf.setsampwidth(audio.get_sample_size(FORMAT))
        wf.setframerate(SAMPLE_RATE); wf.writeframes(b''.join(frames)); wf.close()
        return output_file
    except: return None

def transcribe_microphone(duration=5):
    audio_file = record_audio(duration=duration)
    if not audio_file: return None
    text = transcribe_audio_file(audio_file)
    try: os.remove(audio_file)
    except: pass
    return text

def is_whisper_available(): return WHISPER_AVAILABLE and _load_whisper_model() is not None
def is_microphone_available(): return PYAUDIO_AVAILABLE
