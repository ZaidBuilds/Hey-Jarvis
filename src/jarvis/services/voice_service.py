import time
import threading

from jarvis.config import WAKEWORD_ENABLED
from jarvis.core.logger import setup_logger, logger
from jarvis.audio.integration import start_wake_word_detection, stop_wake_word_detection
from jarvis.services.local_api import start_local_api
from jarvis.plugins.registry import initialize_plugins


def run(stop_event: threading.Event | None = None):
    """
    Headless, offline-first runtime:
    - starts logging
    - starts the local command API
    - starts wake-word detection in the background
    - stays alive until stopped
    """
    setup_logger()
    logger.info("Starting JARVIS service mode (headless)")

    initialize_plugins()
    start_local_api()
    if WAKEWORD_ENABLED:
        try:
            start_wake_word_detection()
        except Exception as exc:
            logger.warning(f"Wake word detection unavailable in service mode: {exc}")
    else:
        logger.info("Wake word detection disabled for service mode")

    try:
        while True:
            if stop_event is not None and stop_event.is_set():
                break
            time.sleep(1)
    except KeyboardInterrupt:
        logger.info("Stopping JARVIS service mode (Ctrl+C)")
    finally:
        try:
            stop_wake_word_detection()
        except Exception:
            pass


def start():
    run(stop_event=None)


