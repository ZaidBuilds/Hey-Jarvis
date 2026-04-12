"""
Voice runtime orchestration for wake-word and offline listening flows.
"""

from __future__ import annotations

import time

from jarvis.config import VOICE_MODE, OFFLINE_LISTEN_SECONDS
from jarvis.core import state
from jarvis.core.logger import logger
from jarvis.brain import interrupt_session, mark_idle, mark_listening
from jarvis.services import ui_bridge


def is_busy() -> bool:
    return bool(getattr(state, "is_speaking", False) or getattr(state, "is_listening", False))


def run_offline_voice_cycle(source: str = "offline") -> bool:
    if is_busy():
        interrupt_session(source=source, client_id="local-voice", reason="barge_in")

    from jarvis.audio.stt import transcribe_microphone_vosk
    from jarvis.core.command import process_command

    state.is_listening = True
    mark_listening(source=source, client_id="local-voice", reason="offline_cycle")
    try:
        text = transcribe_microphone_vosk(timeout_s=OFFLINE_LISTEN_SECONDS)
        if not text:
            logger.info(f"No speech recognized during offline voice cycle ({source}).")
            mark_idle(source=source, client_id="local-voice", reason="no_speech")
            return False

        logger.info(f"Offline voice cycle recognized ({source}): {text}")
        process_command(text, source=source, emit_ui=(VOICE_MODE != "offline"))
        return True
    except Exception as e:
        logger.error(f"Offline voice cycle failed ({source}): {e}")
        mark_idle(source=source, client_id="local-voice", reason="error")
        return False
    finally:
        state.is_listening = False
        time.sleep(0.6)


def request_ui_mic(source: str = "wake_word") -> bool:
    if is_busy():
        interrupt_session(source=source, client_id="dashboard", reason="barge_in")

    logger.info(f"Triggering UI microphone from {source}.")
    try:
        mark_listening(source="ui", client_id="dashboard", reason=source)
        ui_bridge.trigger_mic()
        return True
    except Exception as e:
        logger.error(f"UI microphone trigger failed ({source}): {e}")
        mark_idle(source="ui", client_id="dashboard", reason="mic_trigger_failed")
        return False


def handle_wake_event(source: str = "wake_word") -> bool:
    if getattr(state, "is_speaking", False):
        logger.info(f"Wake event interrupting active speech ({source}).")
        interrupt_session(source=source, reason="wake_barge_in")
    elif getattr(state, "is_listening", False):
        logger.info(f"Ignoring wake event while already listening ({source}).")
        return False

    if VOICE_MODE == "offline":
        return run_offline_voice_cycle(source=source)

    return request_ui_mic(source=source)

