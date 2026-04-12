"""
==========================================================================
  JARVIS WAKE WORD INTEGRATION
  ────────────────────────────
  This module integrates wake word detection into the main Jarvis flow.
  
  HOW IT WORKS:
  ─────────────
  1. Background thread listens for "Jarvis" wake word
  2. When detected, triggers the microphone in the UI
  3. User can then speak their command
  4. Works alongside manual mic button clicks
  
  WAKE WORD OPTIONS:
  ─────────────────
  - Porcupine (pvporcupine): Fast, accurate, requires API key
  - Vosk: Free, open-source, requires model download
  - Custom: Train your own model (advanced)
  
  USAGE:
  ──────
  Start wake word detection:
      start_wake_word_detection()
  
  Stop wake word detection:
      stop_wake_word_detection()
==========================================================================
"""

import threading
import time

# Try to import wake word libraries
try:
    import pvporcupine
    import pyaudio
    PORCUPINE_AVAILABLE = True
except ImportError:
    PORCUPINE_AVAILABLE = False

try:
    from jarvis.audio.wakeword import listen_for_wake_word
    VOSK_AVAILABLE = True
except:
    VOSK_AVAILABLE = False

from jarvis.core.logger import log_wake_word_detected, logger
from jarvis.services.voice_orchestrator import handle_wake_event

# ─────────────────────────────────────────────
#  GLOBAL STATE
# ─────────────────────────────────────────────
_wake_word_thread = None
_wake_word_active = False
_wake_word_stop_event = threading.Event()


from jarvis.core import state

# ─────────────────────────────────────────────
#  WAKE WORD CALLBACK
# ─────────────────────────────────────────────
def _on_wake_word_detected():
    """
    Called when wake word is detected.
    Triggers the microphone in the UI (ui mode) or performs an offline
    listen→transcribe→route cycle (offline mode).
    """
    if state.is_speaking:
        print("🤫 Jarvis is speaking, ignoring wake word.")
        return
    if getattr(state, "is_listening", False):
        return

    log_wake_word_detected()
    print("🔔 Wake word detected!")
    handle_wake_event(source="wake_word")


# ─────────────────────────────────────────────
#  PORCUPINE WAKE WORD (Primary)
# ─────────────────────────────────────────────
def _porcupine_listener():
    """Listen for wake word using Porcupine."""
    if not PORCUPINE_AVAILABLE:
        return
    
    porcupine = None
    paud = None
    audio_stream = None
    
    try:
        # Create Porcupine instance
        # Note: Requires API key from https://console.picovoice.ai/
        # For free tier, you get limited activations
        porcupine = pvporcupine.create(keywords=["jarvis"])
        paud = pyaudio.PyAudio()
        
        audio_stream = paud.open(
            rate=porcupine.sample_rate,
            channels=1,
            format=pyaudio.paInt16,
            input=True,
            frames_per_buffer=porcupine.frame_length
        )
        
        logger.info("Porcupine wake word detection active")
        
        while not _wake_word_stop_event.is_set():
            import struct
            pcm = audio_stream.read(porcupine.frame_length)
            pcm = struct.unpack_from("h" * porcupine.frame_length, pcm)
            
            keyword_index = porcupine.process(pcm)
            
            if keyword_index >= 0:
                _on_wake_word_detected()
                time.sleep(1)  # Prevent duplicate triggers
    
    except Exception as e:
        logger.error(f"Porcupine wake word error: {e}")
    finally:
        if porcupine:
            porcupine.delete()
        if audio_stream:
            audio_stream.close()
        if paud:
            paud.terminate()


# ─────────────────────────────────────────────
#  VOSK WAKE WORD (Fallback)
# ─────────────────────────────────────────────
def _vosk_listener():
    """Listen for wake word using Vosk."""
    if not VOSK_AVAILABLE:
        return
    
    try:
        logger.info("Vosk wake word detection active")
        listen_for_wake_word("jarvis", callback_function=_on_wake_word_detected)
    except Exception as e:
        logger.error(f"Vosk wake word error: {e}")


# ─────────────────────────────────────────────
#  MAIN FUNCTIONS
# ─────────────────────────────────────────────
def start_wake_word_detection():
    """
    Start wake word detection in background thread.
    
    Tries Porcupine first, falls back to Vosk.
    """
    global _wake_word_thread, _wake_word_active
    
    if _wake_word_active:
        logger.warning("Wake word detection already active")
        return
    
    _wake_word_stop_event.clear()
    _wake_word_active = True
    
    # Choose wake word engine
    if PORCUPINE_AVAILABLE:
        logger.info("Using Porcupine for wake word detection")
        _wake_word_thread = threading.Thread(
            target=_porcupine_listener,
            daemon=True,
            name="WakeWord-Porcupine"
        )
    elif VOSK_AVAILABLE:
        logger.info("Using Vosk for wake word detection")
        _wake_word_thread = threading.Thread(
            target=_vosk_listener,
            daemon=True,
            name="WakeWord-Vosk"
        )
    else:
        logger.warning("No wake word detection available. Install pvporcupine or vosk.")
        _wake_word_active = False
        return
    
    _wake_word_thread.start()
    logger.info("Wake word detection started")


def stop_wake_word_detection():
    """Stop wake word detection."""
    global _wake_word_active
    
    if not _wake_word_active:
        return
    
    _wake_word_stop_event.set()
    _wake_word_active = False
    logger.info("Wake word detection stopped")


def is_wake_word_active():
    """Check if wake word detection is running."""
    return _wake_word_active


# ─────────────────────────────────────────────
#  TEST
# ─────────────────────────────────────────────
if __name__ == "__main__":
    print("🧪 Testing Wake Word Integration...\n")
    
    if not PORCUPINE_AVAILABLE and not VOSK_AVAILABLE:
        print("❌ No wake word detection available.")
        print("   Install one of:")
        print("   - pip install pvporcupine pyaudio")
        print("   - pip install vosk sounddevice")
        exit(1)
    
    print("🎧 Starting wake word detection...")
    print("   Say 'Jarvis' to activate!")
    print("   Press Ctrl+C to stop\n")
    
    start_wake_word_detection()
    
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print("\n🛑 Stopping...")
        stop_wake_word_detection()
        print("✅ Test complete!")

