"""
==========================================================================
  JARVIS MAIN ENTRY POINT
  ─────────────────────────
  This is the beating heart of Jarvis. It initializes all systems,
  starts the UI, and orchestrates the entire startup sequence.
  
  STARTUP FLOW:
  ─────────────
  1. Initialize logging
  2. Initialize Eel (Python ↔ Browser bridge)
  3. Initialize plugins
  4. Start wake word detection (if enabled)
  5. Owner authentication (if enabled)
  6. Launch browser UI
  7. Greet the owner
==========================================================================
"""

import os
import threading
import subprocess

from jarvis.core.command import *
from jarvis.core.logger import logger, setup_logger
from jarvis.core import state
from jarvis.config import (
    FACE_AUTH_ENABLED, WAKEWORD_ENABLED,
    OWNER_AUTH_MODE, OWNER_NAME, VISION_ENABLED,
    SECURITY_ENABLED, SERVICE_MODE
)
from jarvis.audio.integration import start_wake_word_detection
from jarvis.plugins.registry import initialize_plugins
from jarvis.ai.features import playAssistantSound
from jarvis.core.personality import get_greeting
from jarvis.utils.eel_compat import eel, EEL_AVAILABLE
from jarvis.services.voice_orchestrator import run_offline_voice_cycle
from jarvis.services import ui_bridge
from jarvis.services.startup import (
    DEFAULT_DASHBOARD_HOST,
    DEFAULT_DASHBOARD_PORT,
    build_dashboard_url,
    launch_dashboard_window,
    wait_for_http_ready,
)


def start():
    if not EEL_AVAILABLE and not SERVICE_MODE:
        raise RuntimeError(
            "Eel is not installed. Install dependencies from requirements.txt "
            "to run the Jarvis dashboard."
        )

    # ── Initialize logging system ──
    setup_logger()
    logger.info("🚀 Starting JARVIS...")
    logger.info(f"   Owner: {OWNER_NAME}")
    logger.info(f"   Auth Mode: {OWNER_AUTH_MODE}")
    logger.info(f"   Vision: {'ON' if VISION_ENABLED else 'OFF'}")
    logger.info(f"   Security: {'ON' if SECURITY_ENABLED else 'OFF'}")
    logger.info(f"   Wake Word: {'ON' if WAKEWORD_ENABLED else 'OFF'}")
    
    web_dir = os.path.join(os.path.dirname(__file__), "ui", "web")
    eel.init(web_dir)

    playAssistantSound()
    
    # ── Create required directories ──
    os.makedirs("data/security_snapshots", exist_ok=True)
    os.makedirs("data/auth", exist_ok=True)
    os.makedirs("logs", exist_ok=True)
    
    # ── Initialize plugin system ──
    initialize_plugins()
    
    # ── Start wake word detection (optional, runs in background) ──
    if WAKEWORD_ENABLED:
        try:
            start_wake_word_detection()
            logger.info("Wake word detection enabled")
        except Exception as e:
            logger.warning(f"Wake word detection not available: {e}")
            logger.info("You can still use the mic button to talk to Jarvis")

    @eel.expose
    def init():
        # ── Show UI Safely ──
        try:
            if hasattr(eel, "hideLoader"):
                eel.hideLoader()
            elif hasattr(eel, "hideStart"):
                eel.hideStart()
        except Exception:
            pass

    @eel.expose
    def triggerMicClick():
        """Handle mic button click from lead dashboard."""
        logger.info("🎤 Dashboard Mic Button Clicked")
        threading.Thread(target=run_offline_voice_cycle, args=("dashboard_button",), daemon=True).start()

        # ── Voice Greeting Routine ──
        def jarvis_wake_up():
            time.sleep(1) # Allow UI to settle
            greeting = get_greeting()
            speak(greeting)
            
            # After greeting, automatically enter listening mode
            try:
                # Trigger the mic click event from Python to JS
                if hasattr(eel, "triggerMicClick"):
                    eel.triggerMicClick()
                # Or directly start the listening sequence
                run_offline_voice_cycle()
            except Exception:
                pass

        threading.Thread(target=jarvis_wake_up, daemon=True).start()

        # ── OWNER AUTHENTICATION ──
        auth_required = OWNER_AUTH_MODE in ("face", "both") or FACE_AUTH_ENABLED
        
        if auth_required:
            speak("Ready for Face Authentication")
            from jarvis.auth.face_auth import AuthenticateFace
            flag = AuthenticateFace(timeout=15)
            if flag == 1:
                eel.hideFaceAuth()
                speak(f"Face Authentication Successful. Welcome back, {OWNER_NAME}.")
                eel.hideFaceAuthSuccess()
                state.owner_authenticated = True
                logger.info(f"🔓 Owner authenticated: {OWNER_NAME}")
            else:
                speak("Face Authentication Failed. Access denied.")
                logger.warning("🚫 Face authentication failed")
                state.owner_authenticated = False
                # Still allow basic access but log it
        else:
            print(f"Face auth disabled (set OWNER_AUTH_MODE='face' in config.py to enable)")
            eel.hideFaceAuth()
            eel.hideFaceAuthSuccess()
            state.owner_authenticated = True  # Auto-authenticated in dev mode

        # Send greeting once per session without blocking on TTS
        if not hasattr(init, "greeting_sent"):
            # ── Phase 4: Time-aware greeting ──
            greeting = get_greeting()
            try:
                # Update UI with greeting text without waiting on voice engine
                eel.DisplayMessage(greeting)
                eel.receiverText(greeting)
            except Exception:
                # UI might not be ready; it's safe to ignore
                pass
            init.greeting_sent = True

        # Now transition from loader screen to main orb UI
        eel.hideStart()
        playAssistantSound()

    def _open_dashboard():
        if SERVICE_MODE:
            logger.info("Service mode enabled; skipping dashboard launch.")
            return

        url = build_dashboard_url(DEFAULT_DASHBOARD_HOST, DEFAULT_DASHBOARD_PORT)
        if not wait_for_http_ready(url, timeout=20.0, interval=0.25):
            logger.warning("Dashboard server was not ready before browser launch attempt.")

        launch_result = launch_dashboard_window(url)
        if launch_result["ok"]:
            if launch_result["method"] == "edge_app":
                logger.info("Dashboard launched in Edge app mode.")
            else:
                logger.info(f"Dashboard launched via {launch_result['method']}.")
            return

        errors = ", ".join(launch_result.get("errors", []))
        logger.error(f"Dashboard launch failed: {errors or 'unknown error'}")

    # ── Phase 8: Global Hotkey to Wake Jarvis ──
    try:
        import keyboard
        from jarvis.core import state
        from jarvis.audio.stt import transcribe_microphone_vosk
        from jarvis.config import OFFLINE_LISTEN_SECONDS
        
        def _trigger_offline_mic():
            if getattr(state, "is_listening", False):
                return
            
            def background_listen():
                logger.info("🎤 Global Hotkey Pressed: Offline Background Mic Triggered")
                try:
                    # Optional short beep to acknowledge hotkey
                    ui_bridge.play_assistant_sound()
                except:
                    pass
                run_offline_voice_cycle(source="global_hotkey")

            import threading
            threading.Thread(target=background_listen, daemon=True).start()
        
        keyboard.add_hotkey('ctrl+z', _trigger_offline_mic)
        logger.info("⌨️  Global Shortcut registered: Ctrl+Z to start OFFLINE mic")
    except ImportError:
        logger.warning("keyboard module not found. Global shortcuts disabled.")

    # ── Phase 11: Proactive AI Monitor ──
    from jarvis.core.proactive import proactive_ai
    proactive_ai.start()

    def _on_close_window(page, sockets):
        logger.info(f"🚫 Window {page} closed. Shutting down Jarvis.")
        import os
        os._exit(0)

    if not SERVICE_MODE:
        threading.Thread(target=_open_dashboard, daemon=True, name="JarvisDashboardLauncher").start()

    eel.start(
        'index.html',
        mode=None,
        host=DEFAULT_DASHBOARD_HOST,
        port=DEFAULT_DASHBOARD_PORT,
        block=True,
        close_callback=_on_close_window,
    )

