"""
Execution path for built-in Jarvis tools.
"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass

from jarvis.core.logger import log_system_action
from jarvis.core.permissions import PermissionBehavior, check_permission
from jarvis.core.personality import remember_last_action
from jarvis.core.tool_contracts import get_tool_contract
from jarvis.core.tool_policy import evaluate_tool_access
from jarvis.brain import ToolInvocationResult as RealtimeToolInvocationResult
from jarvis.brain import record_tool_invocation
from jarvis.services import ui_bridge
from jarvis.tools.registry import ensure_tool_registry, resolve_tool, validate_schema_shape
from jarvis.core import system_control as sc


@dataclass
class ToolExecutionResult:
    action: str
    handled: bool
    success: bool
    message: str | None = None
    error: str | None = None
    denied: bool = False
    approval_required: bool = False
    approval_status: str = "not_required"

def _handled(
    action: str,
    success: bool = True,
    message: str | None = None,
    error: str | None = None,
    denied: bool = False,
    approval_required: bool = False,
    approval_status: str = "not_required",
    artifact_refs=None,
):
    record_tool_invocation(
        RealtimeToolInvocationResult(
            tool_name=action,
            success=success,
            message=message,
            error=error,
            approval_required=approval_required,
            approval_state=approval_status,
            artifact_refs=list(artifact_refs or []),
        )
    )
    return ToolExecutionResult(
        action=action,
        handled=True,
        success=success,
        message=message,
        error=error,
        denied=denied,
        approval_required=approval_required,
        approval_status=approval_status,
    )


def _not_handled(action: str):
    return ToolExecutionResult(action=action, handled=False, success=False)


def _registered_message(payload) -> tuple[bool, str]:
    if isinstance(payload, dict):
        if payload.get("message"):
            return bool(payload.get("ok", True)), str(payload["message"])
        if "content" in payload:
            return bool(payload.get("ok", True)), json.dumps(payload, ensure_ascii=True, indent=2)
        return bool(payload.get("ok", True)), json.dumps(payload, ensure_ascii=True, indent=2)
    return True, str(payload or "")


def _truncate_result(message: str, max_chars: int) -> tuple[str, list[dict]]:
    clean = str(message or "").strip()
    if len(clean) <= max_chars:
        return clean, []
    return (
        clean[: max_chars - 20].rstrip() + "\n... (truncated)",
        [{"type": "tool_output", "label": "Truncated tool output", "path": None}],
    )


def _execute_registered_tool(action, params, speak_fn, source="unknown", client_context=None):
    ensure_tool_registry()
    tool = resolve_tool(action)
    if tool is None or tool.fn is None:
        return None

    normalized_params = dict(params or {})
    if tool.validator:
        valid, reason = tool.validator(normalized_params)
        if not valid:
            message = reason or f"Invalid arguments for {tool.name}."
            speak_fn(message)
            return _handled(tool.name, success=False, message=message, error=message, approval_status="error")

    permission = check_permission(tool, normalized_params, source=source, client_context=client_context)
    if permission.behavior == PermissionBehavior.DENY:
        speak_fn(permission.reason)
        return _handled(tool.name, success=False, message=permission.reason, error=permission.reason, denied=True, approval_status="denied")

    if permission.behavior == PermissionBehavior.ASK:
        speak_fn(permission.reason)
        return _handled(
            tool.name,
            success=False,
            message=permission.reason,
            error=permission.reason,
            approval_required=True,
            approval_status="required",
        )

    try:
        result = tool.fn(**normalized_params)
    except TypeError as exc:
        message = f"Invalid arguments for {tool.name}: {exc}"
        speak_fn(message)
        return _handled(tool.name, success=False, message=message, error=message, approval_status="error")

    success, message = _registered_message(result)
    output_valid, output_error = validate_schema_shape(result, tool.output_schema)
    if not output_valid:
        message = output_error or f"Output schema validation failed for {tool.name}."
        speak_fn(message)
        return _handled(tool.name, success=False, message=message, error=message, approval_status="error")

    message, artifact_refs = _truncate_result(message, max(400, int(tool.max_result_chars or 5000)))
    speak_fn(_truncate_for_speech(message))
    return _handled(tool.name, success=success, message=message, artifact_refs=artifact_refs)


def execute_tool_action(action, params, original_query, speak_fn, source="unknown", client_context=None):
    params = params or {}
    ensure_tool_registry()
    contract = get_tool_contract(action)
    decision = evaluate_tool_access(action, source=source, client_context=client_context) if contract is not None else None
    if decision is not None and not decision.allowed:
        message = decision.reason or f"Action '{action}' is blocked."
        speak_fn(message)
        return _handled(
            action,
            success=False,
            message=message,
            error=message,
            denied=True,
            approval_required=bool(contract and contract.requires_confirmation),
            approval_status="denied",
        )

    registered_result = _execute_registered_tool(action, params, speak_fn, source=source, client_context=client_context)
    if registered_result is not None:
        return registered_result

    try:
        if action == "vision_scan":
            speak_fn("Initializing vision sensors. One moment, Sir.")
            from jarvis.core.vision import scan_objects

            result = scan_objects(timeout=5)
            speak_fn(result)
            return _handled(action, message=result)

        if action == "system_info":
            result = sc.system_info()
            log_system_action("system_info")
            speak_fn(result)
            return _handled(action, message=result)

        if action == "battery_status":
            result = sc.battery_status()
            speak_fn(result)
            return _handled(action, message=result)

        if action == "cpu_usage":
            result = sc.cpu_usage()
            speak_fn(result)
            return _handled(action, message=result)

        if action == "ram_usage":
            result = sc.ram_usage()
            speak_fn(result)
            return _handled(action, message=result)

        if action == "volume_up":
            result = sc.volume_up()
            remember_last_action("volume_up", {}, "increasing volume")
            log_system_action("volume_up")
            speak_fn(result)
            return _handled(action, message=result)

        if action == "volume_down":
            result = sc.volume_down()
            remember_last_action("volume_down", {}, "lowering volume")
            speak_fn(result)
            return _handled(action, message=result)

        if action == "volume_mute":
            result = sc.volume_mute()
            remember_last_action("volume_mute", {}, "muting volume")
            speak_fn(result)
            return _handled(action, message=result)

        if action == "volume_unmute":
            result = sc.volume_unmute()
            remember_last_action("volume_unmute", {}, "unmuting volume")
            speak_fn(result)
            return _handled(action, message=result)

        if action == "set_volume":
            level = params.get("level")
            if level is None:
                speak_fn("What level should I set the volume to?")
                return _handled(action, success=False, message="missing_level")
            result = sc.set_volume(int(level))
            remember_last_action("set_volume", {"level": level}, f"setting volume to {level}%")
            speak_fn(result)
            return _handled(action, message=result)

        if action == "brightness_up":
            result = sc.brightness_up()
            remember_last_action("brightness_up", {}, "increasing brightness")
            speak_fn(result)
            return _handled(action, message=result)

        if action == "brightness_down":
            result = sc.brightness_down()
            remember_last_action("brightness_down", {}, "lowering brightness")
            speak_fn(result)
            return _handled(action, message=result)

        if action == "set_brightness":
            level = params.get("level")
            if level is None:
                speak_fn("What level should I set the brightness to?")
                return _handled(action, success=False, message="missing_level")
            result = sc.set_brightness(int(level))
            remember_last_action("set_brightness", {"level": level}, f"setting brightness to {level}%")
            speak_fn(result)
            return _handled(action, message=result)

        if action == "take_screenshot":
            result = sc.take_screenshot()
            remember_last_action("take_screenshot", {}, "taking a screenshot")
            speak_fn(result)
            return _handled(action, message=result)

        if action == "close_app":
            app_name = str(params.get("app_name") or "").strip()
            if not app_name:
                speak_fn("Which app should I close?")
                return _handled(action, success=False, message="missing_app_name")
            remember_last_action("close_app", {"app_name": app_name}, f"closing {app_name}")
            result = sc.close_app(app_name)
            speak_fn(result)
            return _handled(action, message=result)

        if action == "open_app":
            app_name = str(params.get("app_name") or "").strip()
            if not app_name:
                speak_fn("What should I open?")
                return _handled(action, success=False, message="missing_app_name")
            remember_last_action("open_app", {"app_name": app_name}, f"opening {app_name}")
            result = sc.open_app(app_name)
            if "don't know" in result:
                from jarvis.ai.features import openCommand

                openCommand(f"open {app_name}")
                return _handled(action, message="fallback_open_command")
            speak_fn(result)
            return _handled(action, message=result)

        if action == "list_running_apps":
            result = sc.list_running_apps()
            speak_fn(result)
            return _handled(action, message=result)

        if action == "open_folder":
            folder_name = str(params.get("folder_name") or "downloads").strip() or "downloads"
            result = sc.open_folder(folder_name)
            speak_fn(result)
            return _handled(action, message=result)

        if action == "list_recent_downloads":
            result = sc.list_recent_downloads()
            speak_fn(result)
            return _handled(action, message=result)

        if action == "create_folder":
            folder_name = str(params.get("name") or "").strip()
            if not folder_name:
                speak_fn("What should I name the folder?")
                return _handled(action, success=False, message="missing_folder_name")
            result = sc.create_folder(folder_name)
            speak_fn(result)
            return _handled(action, message=result)

        if action == "organize_desktop":
            result = sc.organize_desktop()
            speak_fn(result)
            return _handled(action, message=result)

        if action == "minimize_all":
            result = sc.minimize_all()
            speak_fn(result)
            return _handled(action, message=result)

        if action == "close_window":
            sc.close_window()
            speak_fn("Window closed.")
            return _handled(action, message="Window closed.")

        if action == "switch_window":
            sc.switch_window()
            speak_fn("Switched.")
            return _handled(action, message="Switched.")

        if action == "maximize_window":
            sc.maximize_window()
            speak_fn("Window maximized.")
            return _handled(action, message="Window maximized.")

        if action == "lock_screen":
            from jarvis.core import security

            result = security.lock_screen()
            return _handled(action, message=result)

        if action == "shutdown":
            if params.get("confirmed"):
                result = sc.shutdown_computer(confirmed=True)
                speak_fn(result)
                return _handled(action, message=result)
            speak_fn("Are you sure? Say 'confirm shutdown' to proceed.")
            return _handled(
                action,
                success=False,
                message="confirmation_required",
                error="confirmation_required",
                approval_required=True,
                approval_status="required",
            )

        if action == "restart":
            if params.get("confirmed"):
                result = sc.restart_computer(confirmed=True)
                speak_fn(result)
                return _handled(action, message=result)
            speak_fn("Are you sure? Say 'confirm restart' to proceed.")
            return _handled(
                action,
                success=False,
                message="confirmation_required",
                error="confirmation_required",
                approval_required=True,
                approval_status="required",
            )

        if action == "sleep":
            speak_fn("Putting the computer to sleep.")
            try:
                sc.sleep_computer()
            except AttributeError:
                os.system("rundll32.exe powrprof.dll,SetSuspendState 0,1,0")
            return _handled(action, message="sleep")

        if action == "security_mode":
            from jarvis.core import security

            result = security.activate_security_mode()
            return _handled(action, message=result)

        if action == "stop_security":
            from jarvis.core import security

            result = security.deactivate_security_mode()
            return _handled(action, message=result)

        if action == "capture_snapshot":
            from jarvis.core import security

            result = security.capture_snapshot()
            return _handled(action, message=result)

        if action == "register_face":
            from jarvis.core import security

            result = security.register_face()
            return _handled(action, message=result)

        if action == "current_time":
            result = sc.current_time()
            speak_fn(result)
            return _handled(action, message=result)

        if action == "current_date":
            result = sc.current_date()
            speak_fn(result)
            return _handled(action, message=result)

        if action == "calculate":
            expression = str(params.get("expression") or "").strip()
            if not expression:
                speak_fn("What should I calculate?")
                return _handled(action, success=False, message="missing_expression")
            result = sc.calculate(expression)
            speak_fn(result)
            return _handled(action, message=result)

        if action == "search_google":
            query = str(params.get("query") or "").strip()
            if not query:
                speak_fn("What should I search for?")
                return _handled(action, success=False, message="missing_query")
            result = sc.search_google(query)
            speak_fn(result)
            return _handled(action, message=result)

        if action == "search_youtube":
            query = str(params.get("query") or "").strip()
            if not query:
                speak_fn("What should I search on YouTube?")
                return _handled(action, success=False, message="missing_query")
            result = sc.search_youtube(query)
            speak_fn(result)
            return _handled(action, message=result)

        if action == "ip_address":
            result = sc.ip_address()
            speak_fn(result)
            return _handled(action, message=result)

        if action == "clear_memory":
            from jarvis.core.memory import memory

            memory.clear()
            speak_fn("Memory cleared, Sir. Starting fresh.")
            return _handled(action, message="memory_cleared")

        if action == "daily_briefing":
            from jarvis.core import proactive

            result = proactive.daily_briefing()
            speak_fn(result)
            return _handled(action, message=result)

        if action == "summarize_clipboard":
            from jarvis.core import automation

            result = automation.summarize_clipboard()
            speak_fn(result)
            return _handled(action, message=result)

        if action == "set_reminder":
            from jarvis.core import automation

            minutes = int(params.get("minutes") or 0)
            task = str(params.get("task") or "a scheduled task").strip() or "a scheduled task"
            if minutes <= 0:
                speak_fn("I need a valid time to set a reminder, Sir.")
                return _handled(action, success=False, message="missing_minutes")
            result = automation.set_reminder(minutes, task)
            speak_fn(result)
            return _handled(action, message=result)

        if action == "execute_workflow":
            from jarvis.core import automation

            workflow_name = str(params.get("workflow_name") or "").strip()
            if not workflow_name:
                speak_fn("Which workflow would you like to execute?")
                return _handled(action, success=False, message="missing_workflow_name")
            result = automation.execute_workflow(workflow_name)
            speak_fn(result)
            return _handled(action, message=result)

        if action == "smart_file_search":
            from jarvis.core import automation

            filename = str(params.get("filename") or "").strip()
            if not filename:
                speak_fn("What file should I look for?")
                return _handled(action, success=False, message="missing_filename")
            result = automation.smart_file_search(filename)
            speak_fn(result)
            return _handled(action, message=result)

        if action == "close_running_app":
            from jarvis.core import automation

            app_name = str(params.get("app_name") or "").strip()
            if not app_name:
                speak_fn("Which application should I close?")
                return _handled(action, success=False, message="missing_app_name")
            result = automation.close_running_app(app_name)
            speak_fn(result)
            return _handled(action, message=result)

        if action == "save_quick_note":
            from jarvis.core import automation

            note_text = str(params.get("note_text") or "").strip()
            if not note_text:
                speak_fn("What should I write down?")
                return _handled(action, success=False, message="missing_note_text")
            result = automation.save_quick_note(note_text)
            speak_fn(result)
            return _handled(action, message=result)

        if action == "read_text_from_screen":
            from jarvis.core import automation

            result = automation.read_text_from_screen()
            speak_fn(result)
            return _handled(action, message=result)

        if action == "continuous_listening_on":
            ui_bridge.toggle_continuous_mode(True)
            speak_fn("Continuous listening mode activated. I am always listening.")
            return _handled(action, message="continuous_listening_on")

        if action == "continuous_listening_off":
            ui_bridge.toggle_continuous_mode(False)
            speak_fn("Continuous listening mode deactivated, Sir.")
            return _handled(action, message="continuous_listening_off")

        # ── SMART TOOLS (ported from Claude Code architecture) ──

        if action == "smart_build":
            description = str(params.get("description") or "").strip()
            if not description:
                speak_fn("What should I build, Sir?")
                return _handled(action, success=False, message="missing_description")
            speak_fn("Let me think about that and build it for you...")
            from jarvis.tools.smart_tools import smart_build
            result = smart_build(description)
            speak_fn(_truncate_for_speech(result))
            return _handled(action, message=result)

        if action == "smart_read_file":
            file_path = str(params.get("file_path") or "").strip()
            if not file_path:
                speak_fn("Which file should I read?")
                return _handled(action, success=False, message="missing_file_path")
            speak_fn("Reading that file now...")
            from jarvis.tools.smart_tools import smart_file_read
            result = smart_file_read(file_path)
            speak_fn(_truncate_for_speech(result))
            return _handled(action, message=result)

        if action == "smart_write_code":
            task = str(params.get("task") or "").strip()
            language = str(params.get("language") or "Python").strip()
            if not task:
                speak_fn("What code should I write?")
                return _handled(action, success=False, message="missing_task")
            speak_fn(f"Writing {language} code for that now...")
            from jarvis.tools.smart_tools import smart_write_code
            result = smart_write_code(task, language)
            speak_fn(_truncate_for_speech(result))
            return _handled(action, message=result)

        if action == "smart_web_search":
            query = str(params.get("query") or "").strip()
            if not query:
                speak_fn("What should I search for?")
                return _handled(action, success=False, message="missing_query")
            speak_fn(f"Searching the web for {query}...")
            from jarvis.tools.smart_tools import smart_web_search
            result = smart_web_search(query)
            speak_fn(_truncate_for_speech(result))
            return _handled(action, message=result)

        if action == "smart_web_fetch":
            url = str(params.get("url") or "").strip()
            if not url:
                speak_fn("Which URL should I fetch?")
                return _handled(action, success=False, message="missing_url")
            speak_fn("Fetching that page now...")
            from jarvis.tools.smart_tools import smart_web_fetch
            result = smart_web_fetch(url)
            speak_fn(_truncate_for_speech(result))
            return _handled(action, message=result)

        if action == "smart_run_command":
            command = str(params.get("command") or "").strip()
            if not command:
                speak_fn("What command should I run?")
                return _handled(action, success=False, message="missing_command")
            speak_fn(f"Running that command now...")
            from jarvis.tools.smart_tools import smart_run_command
            result = smart_run_command(command)
            speak_fn(_truncate_for_speech(result))
            return _handled(action, message=result)

        if action == "smart_grep":
            pattern = str(params.get("pattern") or "").strip()
            search_path = str(params.get("path") or ".").strip()
            if not pattern:
                speak_fn("What pattern should I search for?")
                return _handled(action, success=False, message="missing_pattern")
            speak_fn("Searching through the files...")
            from jarvis.tools.smart_tools import smart_grep
            result = smart_grep(pattern, search_path)
            speak_fn(_truncate_for_speech(result))
            return _handled(action, message=result)

        if action == "save_memory":
            cat = str(params.get("category") or "facts").strip()
            content = str(params.get("content") or "").strip()
            title = str(params.get("title") or "").strip()
            if not content:
                speak_fn("What should I remember, Sir?")
                return _handled(action, success=False, message="missing_content")
            from jarvis.core.memory.long_term import save_memory
            result = save_memory(cat, content, title)
            speak_fn(result)
            return _handled(action, message=result)

        if action == "query_memory":
            q = str(params.get("query") or "").strip()
            if not q:
                speak_fn("What should I look for in my memory, Sir?")
                return _handled(action, success=False, message="missing_query")
            from jarvis.core.memory.long_term import search_memory
            result = search_memory(q)
            speak_fn(result)
            return _handled(action, message=result)

        if action == "smart_find_files":
            pattern = str(params.get("pattern") or "").strip()
            if not pattern:
                speak_fn("What file pattern should I look for?")
                return _handled(action, success=False, message="missing_pattern")
            speak_fn("Looking for those files...")
            from jarvis.tools.smart_tools import smart_find_files
            result = smart_find_files(pattern)
            speak_fn(_truncate_for_speech(result))
            return _handled(action, message=result)

        if action == "smart_todo":
            todo_action = str(params.get("action") or "list").strip()
            text = str(params.get("text") or "").strip()
            from jarvis.tools.smart_tools import smart_todo
            result = smart_todo(todo_action, text)
            speak_fn(result)
            return _handled(action, message=result)

        if action == "smart_browser_agent":
            query = str(params.get("query") or "").strip()
            if not query:
                speak_fn("What should I research deeply?")
                return _handled(action, success=False, message="missing_query")
            speak_fn(f"Sir, I'm starting an agentic research session for {query}...")
            from jarvis.tools.agentic_browser.engine import browse_and_summarize
            result = browse_and_summarize(query)
            speak_fn(_truncate_for_speech(result))
            return _handled(action, message=result)

        if action == "smart_summarize":
            text = str(params.get("text") or "").strip()
            if not text:
                speak_fn("What should I summarize?")
                return _handled(action, success=False, message="missing_text")
            speak_fn("Let me summarize that for you...")
            from jarvis.tools.smart_tools import smart_summarize
            result = smart_summarize(text)
            speak_fn(_truncate_for_speech(result))
            return _handled(action, message=result)

    except Exception as e:
        return _handled(
            action,
            success=False,
            error=str(e),
            approval_required=bool(contract and contract.requires_confirmation),
            approval_status="error",
        )

    return _not_handled(action)


def _truncate_for_speech(text: str, max_chars: int = 400) -> str:
    """Truncate long tool output so TTS doesn't read a novel."""
    text = text.strip()
    if len(text) <= max_chars:
        return text
    # Try to cut at a sentence boundary
    cut = text[:max_chars]
    last_period = cut.rfind(".")
    if last_period > max_chars // 2:
        return cut[:last_period + 1] + " I've displayed the full result on screen."
    return cut + "... I've displayed the full result on screen."

