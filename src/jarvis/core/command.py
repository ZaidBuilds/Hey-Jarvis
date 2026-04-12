"""
==========================================================================
  JARVIS COMMAND CENTER — Phase 3 (AI-Powered Intent)
  ────────────────────────────────────────────────────
  
  THE COMMAND CHAIN (How Jarvis processes EVERY message):
  ──────────────────────────────────────────────────────
  
  Step 1: KEYWORD MATCH (instant, ~0ms)
    ├─ "volume up"     → volume_up()       ✅ Done!
    ├─ "brightness 60" → set_brightness()  ✅ Done!
    └─ "screenshot"    → take_screenshot() ✅ Done!
  
  Step 2: AI INTENT CLASSIFICATION (smart, ~1s) ← NEW IN PHASE 3
    ├─ "make it dimmer"        → AI says brightness_down  ✅ Done!
    ├─ "I can barely hear"     → AI says volume_up        ✅ Done!
    ├─ "get rid of chrome"     → AI says close_app:chrome ✅ Done!
    └─ "who is Elon Musk"      → AI says chat             → Step 3
  
  Step 3: AI CHAT (conversation, ~2s)
    └─ General conversation with Ollama/Groq/Gemini
  
  This is a 3-TIER FALLBACK system:
    Fast keywords → Smart AI intent → Full AI conversation
  
  WHY 3 TIERS?
  ────────────
  - Keywords first: Instant response for clear commands
  - AI intent second: Understands ambiguous commands without full chat
  - AI chat last: For actual conversations, questions, explanations
==========================================================================
"""

import re
import time
from dataclasses import dataclass
from jarvis.utils.eel_compat import eel

from jarvis.brain import (
    attach_task,
    bind_existing_turn,
    clear_thread_context,
    complete_current_turn,
    current_turn_is_interrupted,
    mark_idle,
    record_assistant_output,
    set_active_intent,
)
from jarvis.audio.tts import speak as tts_speak
from jarvis.core import system_control as sc
from jarvis.core.personality import (
    get_quick_response, check_proactive_alerts,
    get_last_action
)
from jarvis.core.logger import log_command, log_error, PerformanceTimer
from jarvis.ai.streaming import stream_ai_response
from jarvis.core.tool_executor import ToolExecutionResult, execute_tool_action
from jarvis.services import ui_bridge


@dataclass
class CommandExecutionResult:
    query: str
    source: str
    handled: bool
    success: bool
    action: str
    error: str | None = None
    approval_required: bool = False
    approval_status: str = "not_required"
    client_id: str | None = None
    client_host: str | None = None
    session_id: str | None = None
    turn_id: str | None = None
    task_id: int | None = None


# ─────────────────────────────────────────────
#  SPEAK
# ─────────────────────────────────────────────
def speak(text, is_streaming=False):
    text = str(text).strip()
    if not text or current_turn_is_interrupted():
        return
    try:
        record_assistant_output(text, is_streaming=is_streaming)
    except Exception:
        pass
    try:
        ui_bridge.display_message(text)
        ui_bridge.receiver_text(text, is_streaming)
    except Exception as e:
        print(f"[UI] Could not update display: {e}")
    if not is_streaming and not current_turn_is_interrupted():  # Only speak when complete
        tts_speak(text)


# ─────────────────────────────────────────────
#  HELPERS
# ─────────────────────────────────────────────
def _extract_number(text):
    match = re.search(r'(\d+)', text)
    return int(match.group(1)) if match else None

def _extract_after(text, keyword):
    parts = text.split(keyword, 1)
    return parts[1].strip() if len(parts) > 1 else ""

def _has_any(query, keywords):
    return any(kw in query for kw in keywords)


# ─────────────────────────────────────────────
#  MAIN ROUTER
# ─────────────────────────────────────────────
@eel.expose
def allCommands(message=1):
    from jarvis.brain.runtime import submit_task

    text = "" if message == 1 else str(message or "").strip()
    if not text:
        return {"ok": False, "error": "empty_command"}

    return submit_task(
        goal=text,
        source="ui",
        payload={"emit_ui": True},
        client_id="dashboard",
        wait=False,
        compatibility_mode=True,
    )


def process_command(message=1, source="unknown", emit_ui=True, audit_context=None, client_context=None):
    audit_context = dict(audit_context or {})
    if message == 1 or not message:
        print("⚠️ No command received")
        if emit_ui:
            ui_bridge.show_idle()
        mark_idle(source=source, client_id=audit_context.get("client_id"), session_id=audit_context.get("session_id"))
        return CommandExecutionResult(query="", source=source, handled=False, success=False, action="empty")

    query = str(message).strip().lower()
    if not query:
        print("⚠️ Empty command received")
        if emit_ui:
            ui_bridge.show_idle()
        mark_idle(source=source, client_id=audit_context.get("client_id"), session_id=audit_context.get("session_id"))
        return CommandExecutionResult(query="", source=source, handled=False, success=False, action="empty")

    session_id = None
    turn_id = None
    client_id = audit_context.get("client_id") or ("dashboard" if source == "ui" else None)
    if client_id and not audit_context.get("client_id"):
        audit_context["client_id"] = client_id
    task_id = audit_context.get("task_id")
    realtime_context = bind_existing_turn(
        source=source,
        client_id=client_id,
        session_id=audit_context.get("session_id"),
        turn_id=audit_context.get("turn_id"),
        transcript=query,
        task_id=task_id,
    )
    session_id = realtime_context.get("session_id")
    turn_id = realtime_context.get("turn_id")
    attach_task(task_id)

    print(f"\n{'='*50}")
    print(f"📝 Command: {query}")
    print(f"{'='*50}")
    if emit_ui:
        try:
            print(f"DEBUG: Emitting sender_text to UI: {query}")
            ui_bridge.sender_text(query)
        except Exception as e:
            print(f"DEBUG: Failed to emit sender_text to UI: {e}")
    
    start_time = time.time()
    action_name = "unknown"

    try:
        # ── TIER 0: Quick Personality Responses (instant) ──
        quick = get_quick_response(query)
        if quick:
            print(f"⚡ Quick response matched")
            set_active_intent("quick_response")
            speak(quick)
            action_name = "quick_response"
            return _complete_command(
                query,
                source,
                True,
                True,
                action_name,
                emit_ui,
                duration_ms=(time.time() - start_time) * 1000,
                session_id=session_id,
                turn_id=turn_id,
                task_id=task_id,
            )
        
        # ── TIER 0.5: Plugin System (before keywords) ──
        from jarvis.plugins.registry import execute_plugin
        plugin_result = execute_plugin(query, source=source, client_context=client_context)
        if plugin_result.handled:
            print(f"🔌 Plugin handled query")
            set_active_intent(f"plugin:{plugin_result.plugin_name or 'plugin'}")
            if plugin_result.response:
                speak(plugin_result.response)
            action_name = "plugin" if plugin_result.success else "plugin_denied"
            return _complete_command(
                query,
                source,
                True,
                plugin_result.success,
                action_name,
                emit_ui,
                error=plugin_result.error or (plugin_result.response if not plugin_result.success else None),
                approval_status="denied" if plugin_result.denied else "not_required",
                client_id=audit_context.get("client_id"),
                client_host=audit_context.get("client_host"),
                duration_ms=(time.time() - start_time) * 1000,
                session_id=session_id,
                turn_id=turn_id,
                task_id=task_id,
            )
        
        # ── "DO THAT AGAIN" support ──
        if _has_any(query, ["do that again", "again please", "repeat that", "one more time", "do it again"]):
            last = get_last_action()
            if last["action"]:
                print(f"🔁 Repeating last action: {last['action']}")
                set_active_intent(last["action"])
                repeat_result = _execute_action(last["action"], last["params"], query, source=source, client_context=client_context)
                if repeat_result.handled and repeat_result.success:
                    speak(f"Done, Sir. Repeated: {last['description']}")
                elif not repeat_result.handled:
                    speak("I couldn't repeat that action, Sir.")
                    return _complete_command(
                        query,
                        source,
                        False,
                        False,
                        "repeat",
                        emit_ui,
                        error="repeat_not_handled",
                        duration_ms=(time.time() - start_time) * 1000,
                        session_id=session_id,
                        turn_id=turn_id,
                        task_id=task_id,
                    )
            else:
                set_active_intent("repeat")
                speak("I haven't done anything yet to repeat, Sir.")
            action_name = "repeat"
            return _complete_command(
                query,
                source,
                True,
                bool(last["action"]) and repeat_result.success if last["action"] else True,
                action_name,
                emit_ui,
                error=(repeat_result.error or repeat_result.message) if last["action"] and not repeat_result.success else None,
                approval_required=repeat_result.approval_required if last["action"] else False,
                approval_status=repeat_result.approval_status if last["action"] else "not_required",
                client_id=audit_context.get("client_id"),
                client_host=audit_context.get("client_host"),
                duration_ms=(time.time() - start_time) * 1000,
                session_id=session_id,
                turn_id=turn_id,
                task_id=task_id,
            )
        
        # ── TIER 1: Fast Keyword Matching ──
        route_result = _route_keywords(query, source=source, client_context=client_context)
        
        if not route_result.handled:
            # ── TIER 2: AI Intent Classification ──
            print("🧠 Tier 1 (keywords) didn't match → trying Tier 2 (AI intent)...")
            route_result = _route_ai_intent(query, source=source, client_context=client_context)
        set_active_intent(route_result.action if route_result.handled else "chat")

        if not route_result.handled:
            # ── TIER 3: Full AI Conversation (with streaming) ──
            print("💬 Tier 2 (AI intent) → chat → sending to AI brain...")
            with PerformanceTimer("ai_chat"):
                response = stream_ai_response(query)
                if not response:
                    # Fallback to non-streaming
                    from jarvis.ai.features import ai_respond
                    ai_respond(query)
            action_name = "ai_chat"
            handled = False
            success = True
        else:
            action_name = route_result.action
            handled = route_result.handled
            success = route_result.success
        
        # ── Proactive Alerts (after each command) ──
        if handled and success:
            alert = check_proactive_alerts()
            if alert:
                print(f"⚡ Proactive alert: {alert}")
                speak(alert)
        
        duration_ms = (time.time() - start_time) * 1000
        return _complete_command(
            query,
            source,
            bool(handled),
            bool(success),
            action_name,
            emit_ui,
            error=(route_result.error or route_result.message) if handled and not success else None,
            approval_required=route_result.approval_required if handled else False,
            approval_status=route_result.approval_status if handled else "not_required",
            client_id=audit_context.get("client_id"),
            client_host=audit_context.get("client_host"),
            duration_ms=duration_ms,
            session_id=session_id,
            turn_id=turn_id,
            task_id=task_id,
        )

    except Exception as e:
        print(f"❌ Command error: {e}")
        import traceback
        traceback.print_exc()
        log_error(f"Command error: {query}", exception=e)
        if not current_turn_is_interrupted():
            speak("Sorry, something went wrong.")
        return _complete_command(
            query,
            source,
            False,
            False,
            "error",
            emit_ui,
            error=str(e),
            client_id=audit_context.get("client_id"),
            client_host=audit_context.get("client_host"),
            duration_ms=(time.time() - start_time) * 1000,
            session_id=session_id,
            turn_id=turn_id,
            task_id=task_id,
        )


def _complete_command(
    query,
    source,
    handled,
    success,
    action,
    emit_ui,
    error=None,
    approval_required=False,
    approval_status="not_required",
    client_id=None,
    client_host=None,
    duration_ms=None,
    session_id=None,
    turn_id=None,
    task_id=None,
):
    if emit_ui and not current_turn_is_interrupted():
        try:
            ui_bridge.response_complete()
        except Exception:
            pass
    if current_turn_is_interrupted():
        clear_thread_context()
    else:
        complete_current_turn(success=success, approval_state=approval_status, error=error if not success else None)
    if query:
        log_command(
            query,
            action=action,
            duration_ms=duration_ms,
            success=success,
            source=source,
            client_id=client_id,
            client_host=client_host,
            error=error,
            approval_required=approval_required,
            approval_status=approval_status,
        )
    return CommandExecutionResult(
        query=query,
        source=source,
        handled=handled,
        success=success,
        action=action,
        error=error,
        approval_required=approval_required,
        approval_status=approval_status,
        client_id=client_id,
        client_host=client_host,
        session_id=session_id,
        turn_id=turn_id,
        task_id=task_id,
    )


# ═══════════════════════════════════════════════
#  TIER 2: AI INTENT CLASSIFICATION (NEW!)
# ═══════════════════════════════════════════════
def _route_ai_intent(query, source="unknown", client_context=None):
    """
    Use AI to understand what the user wants and execute it.
    
    This is the MAGIC of Phase 3:
    "I can barely see the screen" → AI understands → brightness_up()
    
    Returns True if handled, False if should go to AI chat.
    """
    from jarvis.ai.intent import classify_intent
    
    intent = classify_intent(query)
    if not intent:
        return ToolExecutionResult(action="intent_unavailable", handled=False, success=False)
    
    action = intent.get("action", "chat")
    params = intent.get("params", {})
    mood = intent.get("mood", "neutral")
    
    print(f"🎯 AI Intent: action={action}, params={params}, mood={mood}")
    
    # ── Execute the classified action ──
    if action == "chat":
        return ToolExecutionResult(action="chat", handled=False, success=False)

    return _execute_action(action, params, query, source=source, client_context=client_context)


def _execute_action(action, params, original_query, source="unknown", client_context=None):
    return execute_tool_action(action, params, original_query, speak, source=source, client_context=client_context)


# ═══════════════════════════════════════════════
#  TIER 1: KEYWORD MATCHING (Fast Path)
# ═══════════════════════════════════════════════
def _route_keywords(query, source="unknown", client_context=None):
    """
    Fast keyword matching. Handles obvious commands instantly.
    Returns True if handled, False to pass to AI intent.
    """
    
    # ── VOLUME ──
    if "volume" in query or _has_any(query, ["louder", "quieter"]):
        number = _extract_number(query)
        if number is not None and _has_any(query, ["set", "to", "at"]):
            return _execute_action("set_volume", {"level": number}, query, source=source, client_context=client_context)
        if _has_any(query, ["up", "increase", "raise", "higher", "louder", "more", "boost"]):
            return _execute_action("volume_up", {}, query, source=source, client_context=client_context)
        if _has_any(query, ["down", "decrease", "lower", "reduce", "quieter", "less", "soft"]):
            return _execute_action("volume_down", {}, query, source=source, client_context=client_context)
        if number is not None:
            return _execute_action("set_volume", {"level": number}, query, source=source, client_context=client_context)
    
    # ── MUTE ──
    if "unmute" in query:
        return _execute_action("volume_unmute", {}, query, source=source, client_context=client_context)
    if "mute" in query:
        return _execute_action("volume_mute", {}, query, source=source, client_context=client_context)
    
    # ── BRIGHTNESS ──
    if "brightness" in query or _has_any(query, ["brighter", "dimmer"]):
        number = _extract_number(query)
        if number is not None and _has_any(query, ["set", "to", "at", "change"]):
            return _execute_action("set_brightness", {"level": number}, query, source=source, client_context=client_context)
        if _has_any(query, ["up", "increase", "raise", "higher", "brighter", "more", "boost"]):
            return _execute_action("brightness_up", {}, query, source=source, client_context=client_context)
        if _has_any(query, ["down", "decrease", "lower", "reduce", "dimmer", "dim", "less"]):
            return _execute_action("brightness_down", {}, query, source=source, client_context=client_context)
        if number is not None:
            return _execute_action("set_brightness", {"level": number}, query, source=source, client_context=client_context)
    
    # ── SCREENSHOT ──
    if _has_any(query, ["screenshot", "screen shot", "screen capture"]):
        return _execute_action("take_screenshot", {}, query, source=source, client_context=client_context)
    
    # ── BATTERY / SYSTEM ──
    if "battery" in query: return _execute_action("battery_status", {}, query, source=source, client_context=client_context)
    if _has_any(query, ["system info", "system status"]): return _execute_action("system_info", {}, query, source=source, client_context=client_context)
    if _has_any(query, ["cpu usage", "cpu load"]): return _execute_action("cpu_usage", {}, query, source=source, client_context=client_context)
    if _has_any(query, ["ram usage", "memory usage"]): return _execute_action("ram_usage", {}, query, source=source, client_context=client_context)
    
    # ── TIME/DATE ──
    if _has_any(query, ["what time", "current time"]): return _execute_action("current_time", {}, query, source=source, client_context=client_context)
    if _has_any(query, ["what date", "current date"]): return _execute_action("current_date", {}, query, source=source, client_context=client_context)
    
    # ── APPS ──
    if _has_any(query, ["running apps", "list apps"]): return _execute_action("list_running_apps", {}, query, source=source, client_context=client_context)
    if "close" in query and not _has_any(query, ["window", "this"]):
        app = _extract_after(query, "close").strip()
        if app: return _execute_action("close_app", {"app_name": app}, query, source=source, client_context=client_context)
    
    # ── WINDOWS ──
    if _has_any(query, ["minimize all", "show desktop"]): return _execute_action("minimize_all", {}, query, source=source, client_context=client_context)
    if _has_any(query, ["close window", "close this"]): return _execute_action("close_window", {}, query, source=source, client_context=client_context)
    if "switch window" in query: return _execute_action("switch_window", {}, query, source=source, client_context=client_context)
    if "maximize" in query: return _execute_action("maximize_window", {}, query, source=source, client_context=client_context)
    
    # ── SECURITY/POWER ──
    if _has_any(query, ["confirm shutdown", "yes shutdown now"]):
        return _execute_action("shutdown", {"confirmed": True}, query, source=source, client_context=client_context)
    if _has_any(query, ["confirm restart", "confirm reboot", "yes restart now"]):
        return _execute_action("restart", {"confirmed": True}, query, source=source, client_context=client_context)
    if _has_any(query, ["lock screen", "lock computer"]): return _execute_action("lock_screen", {}, query, source=source, client_context=client_context)
    if _has_any(query, ["shutdown", "shut down", "power off"]): return _execute_action("shutdown", {}, query, source=source, client_context=client_context)
    if _has_any(query, ["restart", "reboot"]): return _execute_action("restart", {}, query, source=source, client_context=client_context)
    if "sleep" in query: return _execute_action("sleep", {}, query, source=source, client_context=client_context)
    
    # ── MEMORY ──
    if _has_any(query, ["clear memory", "forget everything"]): return _execute_action("clear_memory", {}, query, source=source, client_context=client_context)
    
    # ── IP ──
    if "ip address" in query: return _execute_action("ip_address", {}, query, source=source, client_context=client_context)
    
    # ── SEARCH ──
    if "search google for" in query:
        q = _extract_after(query, "search google for")
        return _execute_action("search_google", {"query": q}, query, source=source, client_context=client_context)
    if "search youtube for" in query:
        q = _extract_after(query, "search youtube for")
        return _execute_action("search_youtube", {"query": q}, query, source=source, client_context=client_context)
    
    # ── VISION ──
    if _has_any(query, ["what do you see", "what can you see", "look around",
                        "scan the room", "scan room", "scan my room", "identify objects",
                        "what's in front", "what is around", "show me what you see",
                        "use your eyes", "use your camera", "vision scan",
                        "what's around me", "describe what you see"]):
        return _execute_action("vision_scan", {}, query, source=source, client_context=client_context)
    
    # ── SECURITY ──
    if _has_any(query, ["security mode", "watch my room", "scan for intruders",
                        "start monitoring", "guard the room", "watch for intruders",
                        "protect my room", "enable security", "start security", "activate security mode"]):
        return _execute_action("security_mode", {}, query, source=source, client_context=client_context)
    if _has_any(query, ["stop security", "disable security", "stop monitoring",
                        "security off", "stop watching", "stop guarding"]):
        return _execute_action("stop_security", {}, query, source=source, client_context=client_context)
    if _has_any(query, ["take a photo", "take photo", "capture photo", "take a picture",
                        "capture snapshot", "snap a photo", "take a snap"]):
        return _execute_action("capture_snapshot", {}, query, source=source, client_context=client_context)

    # ── SMART TOOLS (ported from Claude Code architecture) ──

    # Build / Create
    if _has_any(query, ["build me", "build a", "create a project", "make me a", "make a",
                        "generate a project", "scaffold"]):
        desc = query
        for prefix in ["build me", "build a", "create a project for", "create a project",
                        "make me a", "make a", "generate a project for", "scaffold"]:
            desc = desc.replace(prefix, "").strip()
        if desc:
            return _execute_action("smart_build", {"description": desc}, query, source=source, client_context=client_context)

    # Write code
    if _has_any(query, ["write code", "write a script", "code for", "write a program",
                        "write python", "write javascript", "write a function"]):
        task = query
        lang = "Python"
        for prefix in ["write code for", "write code to", "write a script for",
                        "write a script to", "write a program for", "write a program to",
                        "write a function for", "write a function to"]:
            task = task.replace(prefix, "").strip()
        if "javascript" in query.lower():
            lang = "JavaScript"
        elif "java " in query.lower():
            lang = "Java"
        elif "rust" in query.lower():
            lang = "Rust"
        elif "go " in query.lower() or "golang" in query.lower():
            lang = "Go"
        elif "html" in query.lower():
            lang = "HTML"
        return _execute_action("smart_write_code", {"task": task, "language": lang}, query, source=source, client_context=client_context)

    # Read file
    if _has_any(query, ["read file", "read the file", "show me the file", "open file",
                        "explain the file", "read this file", "what's in the file"]):
        path = query
        for prefix in ["read file", "read the file", "show me the file", "open file",
                        "explain the file", "read this file", "what's in the file"]:
            path = path.replace(prefix, "").strip()
        if path:
            return _execute_action("smart_read_file", {"file_path": path}, query, source=source, client_context=client_context)

    # Web search
    if _has_any(query, ["search for", "search the web", "look up", "find info",
                        "search about", "what is the latest", "google"]):
        q = query
        for prefix in ["search for", "search the web for", "look up", "find info on",
                        "find info about", "search about", "google"]:
            q = q.replace(prefix, "").strip()
        if q:
            return _execute_action("smart_web_search", {"query": q}, query, source=source, client_context=client_context)

    # Web fetch
    if _has_any(query, ["fetch url", "fetch this url", "read url", "read this page",
                        "get the page", "scrape"]):
        url = query
        for prefix in ["fetch url", "fetch this url", "read url", "read this page",
                        "get the page", "scrape"]:
            url = url.replace(prefix, "").strip()
        if url:
            return _execute_action("smart_web_fetch", {"url": url}, query, source=source, client_context=client_context)

    # Run command
    if _has_any(query, ["run command", "run the command", "execute command",
                        "run this command", "terminal", "run in terminal"]):
        cmd = query
        for prefix in ["run command", "run the command", "execute command",
                        "run this command", "run in terminal"]:
            cmd = cmd.replace(prefix, "").strip()
        if cmd:
            return _execute_action("smart_run_command", {"command": cmd}, query, source=source, client_context=client_context)

    # Grep / search code
    if _has_any(query, ["search code for", "grep for", "find in code",
                        "search in files for", "search files for"]):
        pattern = query
        for prefix in ["search code for", "grep for", "find in code",
                        "search in files for", "search files for"]:
            pattern = pattern.replace(prefix, "").strip()
        if pattern:
            return _execute_action("smart_grep", {"pattern": pattern, "path": "."}, query, source=source, client_context=client_context)

    # Find files
    if _has_any(query, ["find files", "find all files", "list files", "find file named",
                        "locate file", "find python files", "find javascript files"]):
        pat = "*.py" if "python" in query else "*.js" if "javascript" in query else "*.*"
        for prefix in ["find files matching", "find files", "find all files",
                        "list files", "find file named", "locate file"]:
            candidate = query.replace(prefix, "").strip()
            if candidate != query:
                pat = candidate or pat
                break
        return _execute_action("smart_find_files", {"pattern": pat}, query, source=source, client_context=client_context)

    # Todo
    if _has_any(query, ["add to my todo", "add todo", "add to todo list", "add task",
                        "show my todos", "show todo list", "my tasks", "show my tasks",
                        "mark task done", "remove task", "complete task"]):
        if _has_any(query, ["show", "list", "my tasks", "my todos", "show todo"]):
            return _execute_action("smart_todo", {"action": "list", "text": ""}, query, source=source, client_context=client_context)
        elif _has_any(query, ["done", "complete", "mark"]):
            text = query
            for w in ["mark task done", "complete task", "mark done", "done"]:
                text = text.replace(w, "").strip()
            return _execute_action("smart_todo", {"action": "done", "text": text}, query, source=source, client_context=client_context)
        elif _has_any(query, ["remove", "delete"]):
            text = query
            for w in ["remove task", "delete task", "remove todo"]:
                text = text.replace(w, "").strip()
            return _execute_action("smart_todo", {"action": "remove", "text": text}, query, source=source, client_context=client_context)
        else:
            text = query
            for w in ["add to my todo", "add todo", "add to todo list", "add task"]:
                text = text.replace(w, "").strip()
            return _execute_action("smart_todo", {"action": "add", "text": text}, query, source=source, client_context=client_context)

    # Summarize
    if _has_any(query, ["summarize", "give me a summary", "summarise", "tldr"]):
        text = query
        for prefix in ["summarize", "give me a summary of", "give me a summary",
                        "summarise", "tldr"]:
            text = text.replace(prefix, "").strip()
        if text:
            return _execute_action("smart_summarize", {"text": text}, query, source=source, client_context=client_context)

    # ── APPS (Open/Close) ──
    if "open" in query:
        app_name = _extract_after(query, "open").strip()
        if app_name:
            return _execute_action("open_app", {"app_name": app_name}, query, source=source, client_context=client_context)
    
    # Nothing matched
    return ToolExecutionResult(action="none", handled=False, success=False)



# ─────────────────────────────────────────────
#  SUB-ROUTERS
# ─────────────────────────────────────────────
def _handle_volume(query):
    number = _extract_number(query)
    if number is not None and _has_any(query, ["set", "to", "at"]):
        speak(sc.set_volume(number))
        return True
    if _has_any(query, ["up", "increase", "raise", "higher", "louder", "more", "boost"]):
        speak(sc.volume_up(number if number and number <= 20 else 5))
        return True
    if _has_any(query, ["down", "decrease", "lower", "reduce", "quieter", "less", "soft"]):
        speak(sc.volume_down(number if number and number <= 20 else 5))
        return True
    if "mute" in query:
        speak(sc.volume_mute())
        return True
    if number is not None:
        speak(sc.set_volume(number))
        return True
    speak("Increase, decrease, or set volume to what level?")
    return True


def _handle_brightness(query):
    number = _extract_number(query)
    if number is not None and _has_any(query, ["set", "to", "at", "change"]):
        speak(sc.set_brightness(number))
        return True
    if _has_any(query, ["up", "increase", "raise", "higher", "brighter", "more", "boost"]):
        speak(sc.brightness_up(number if number and number <= 50 else 20))
        return True
    if _has_any(query, ["down", "decrease", "lower", "reduce", "dimmer", "dim", "less"]):
        speak(sc.brightness_down(number if number and number <= 50 else 20))
        return True
    if number is not None:
        speak(sc.set_brightness(number))
        return True
    speak("Increase, decrease, or set brightness to what level?")
    return True

