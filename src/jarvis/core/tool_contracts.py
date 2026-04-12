"""
Explicit tool contracts for built-in Jarvis actions.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass


@dataclass(frozen=True)
class ToolContract:
    action: str
    group: str
    description: str
    kind: str = "execution_tool"
    permissions: tuple[str, ...] = ()
    capabilities: tuple[str, ...] = ()
    risk_level: str = "low"
    approval_policy: str = "auto"
    requires_confirmation: bool = False
    allowed_sources: tuple[str, ...] = ()
    offline_supported: bool = True

    def as_dict(self) -> dict:
        payload = asdict(self)
        payload["permissions"] = list(self.permissions)
        payload["capabilities"] = list(self.capabilities)
        payload["allowed_sources"] = list(self.allowed_sources)
        return payload


BUILTIN_TOOL_CONTRACTS = {
    "system_info": ToolContract("system_info", "assistant_core", "Read overall system status", ("system_metrics",)),
    "battery_status": ToolContract("battery_status", "assistant_core", "Read battery status", ("system_metrics",)),
    "cpu_usage": ToolContract("cpu_usage", "assistant_core", "Read CPU usage", ("system_metrics",)),
    "ram_usage": ToolContract("ram_usage", "assistant_core", "Read RAM usage", ("system_metrics",)),
    "current_time": ToolContract("current_time", "assistant_core", "Read the current time"),
    "current_date": ToolContract("current_date", "assistant_core", "Read the current date"),
    "ip_address": ToolContract("ip_address", "assistant_core", "Read the local IP address", ("system_metrics",)),
    "clear_memory": ToolContract("clear_memory", "assistant_core", "Clear assistant memory", risk_level="medium"),
    "daily_briefing": ToolContract("daily_briefing", "assistant_core", "Generate the daily briefing", ("system_metrics",), risk_level="low"),
    "continuous_listening_on": ToolContract("continuous_listening_on", "assistant_core", "Enable continuous listening", risk_level="medium"),
    "continuous_listening_off": ToolContract("continuous_listening_off", "assistant_core", "Disable continuous listening", risk_level="medium"),
    "volume_up": ToolContract("volume_up", "media_control", "Raise system volume", ("desktop_automation",), risk_level="medium"),
    "volume_down": ToolContract("volume_down", "media_control", "Lower system volume", ("desktop_automation",), risk_level="medium"),
    "volume_mute": ToolContract("volume_mute", "media_control", "Mute system volume", ("desktop_automation",), risk_level="medium"),
    "volume_unmute": ToolContract("volume_unmute", "media_control", "Unmute system volume", ("desktop_automation",), risk_level="medium"),
    "set_volume": ToolContract("set_volume", "media_control", "Set system volume", ("desktop_automation",), risk_level="medium"),
    "brightness_up": ToolContract("brightness_up", "display_control", "Increase display brightness", ("display_control",), risk_level="medium"),
    "brightness_down": ToolContract("brightness_down", "display_control", "Decrease display brightness", ("display_control",), risk_level="medium"),
    "set_brightness": ToolContract("set_brightness", "display_control", "Set display brightness", ("display_control",), risk_level="medium"),
    "take_screenshot": ToolContract("take_screenshot", "display_control", "Capture a screenshot", permissions=("display_control", "filesystem"), capabilities=("screen.capture",), risk_level="high", approval_policy="operator"),
    "open_app": ToolContract("open_app", "applications", "Open an application or website", ("process_control", "desktop_automation"), risk_level="medium"),
    "close_app": ToolContract("close_app", "applications", "Close an application by name", permissions=("process_control",), capabilities=("app.close",), risk_level="high", approval_policy="operator"),
    "list_running_apps": ToolContract("list_running_apps", "applications", "List running applications", ("process_control",), risk_level="medium"),
    "minimize_all": ToolContract("minimize_all", "applications", "Minimize all windows", ("desktop_automation",), risk_level="medium"),
    "close_window": ToolContract("close_window", "applications", "Close the active window", permissions=("desktop_automation",), capabilities=("window.close",), risk_level="high", approval_policy="operator"),
    "switch_window": ToolContract("switch_window", "applications", "Switch the active window", ("desktop_automation",), risk_level="medium"),
    "maximize_window": ToolContract("maximize_window", "applications", "Maximize the active window", ("desktop_automation",), risk_level="medium"),
    "open_folder": ToolContract("open_folder", "files", "Open a known folder", ("filesystem",), risk_level="medium"),
    "list_recent_downloads": ToolContract("list_recent_downloads", "files", "List recent downloads", ("filesystem",), risk_level="low"),
    "create_folder": ToolContract("create_folder", "files", "Create a folder", ("filesystem",), risk_level="medium"),
    "smart_file_search": ToolContract("smart_file_search", "files", "Search and open matching files", ("filesystem",), risk_level="medium"),
    "save_quick_note": ToolContract("save_quick_note", "files", "Save a quick note to disk", ("filesystem",), risk_level="medium"),
    "lock_screen": ToolContract("lock_screen", "security_vision", "Lock the machine", permissions=("security", "desktop_automation"), capabilities=("security.lock",), risk_level="high", approval_policy="operator"),
    "security_mode": ToolContract("security_mode", "security_vision", "Enable sentry mode", permissions=("camera", "security"), capabilities=("security.monitoring",), risk_level="high", approval_policy="operator"),
    "stop_security": ToolContract("stop_security", "security_vision", "Disable sentry mode", ("camera", "security"), risk_level="medium"),
    "capture_snapshot": ToolContract("capture_snapshot", "security_vision", "Capture a camera snapshot", permissions=("camera", "filesystem"), capabilities=("camera.snapshot",), risk_level="high", approval_policy="operator"),
    "register_face": ToolContract("register_face", "security_vision", "Register the owner's face", permissions=("camera", "security", "filesystem"), capabilities=("camera.face_register",), risk_level="high", approval_policy="operator"),
    "vision_scan": ToolContract("vision_scan", "security_vision", "Scan the room using the camera", ("camera",), risk_level="medium"),
    "search_google": ToolContract("search_google", "search_and_web", "Search Google in the browser", permissions=("network",), capabilities=("web.search",), risk_level="low", offline_supported=False),
    "search_youtube": ToolContract("search_youtube", "search_and_web", "Search YouTube in the browser", permissions=("network",), capabilities=("web.search",), risk_level="low", offline_supported=False),
    "summarize_clipboard": ToolContract("summarize_clipboard", "automation", "Summarize clipboard contents", ("clipboard",), risk_level="medium"),
    "set_reminder": ToolContract("set_reminder", "automation", "Create a reminder", ("workflow",), risk_level="low"),
    "execute_workflow": ToolContract("execute_workflow", "automation", "Execute a named workflow", permissions=("workflow", "desktop_automation"), capabilities=("workflow.execute",), risk_level="high", approval_policy="operator"),
    "close_running_app": ToolContract("close_running_app", "automation", "Terminate a running app", ("process_control",), risk_level="high"),
    "read_text_from_screen": ToolContract("read_text_from_screen", "automation", "Run OCR against the current screen", ("display_control",), risk_level="medium"),
    "shutdown": ToolContract("shutdown", "power", "Shut down the machine", permissions=("power",), capabilities=("power.shutdown",), risk_level="critical", approval_policy="confirm", requires_confirmation=True),
    "restart": ToolContract("restart", "power", "Restart the machine", permissions=("power",), capabilities=("power.restart",), risk_level="critical", approval_policy="confirm", requires_confirmation=True),
    "sleep": ToolContract("sleep", "power", "Put the machine to sleep", ("power",), risk_level="high"),
    # ── Smart Tools (ported from Claude Code architecture) ──
    "smart_build": ToolContract("smart_build", "smart_tools", "Build a project using AI", permissions=("filesystem", "network"), capabilities=("code.plan", "code.generate", "filesystem.write"), risk_level="high", approval_policy="operator", offline_supported=False),
    "smart_read_file": ToolContract("smart_read_file", "smart_tools", "Read and explain a file", ("filesystem",), risk_level="low"),
    "smart_write_code": ToolContract("smart_write_code", "smart_tools", "Generate and save code using AI", permissions=("filesystem",), capabilities=("code.generate", "filesystem.write"), risk_level="high", approval_policy="operator"),
    "smart_web_search": ToolContract("smart_web_search", "smart_tools", "Search the web via DuckDuckGo", permissions=("network",), capabilities=("web.search",), risk_level="low", offline_supported=False),
    "smart_web_fetch": ToolContract("smart_web_fetch", "smart_tools", "Fetch and read a URL", permissions=("network",), capabilities=("web.fetch",), risk_level="low", offline_supported=False),
    "smart_run_command": ToolContract("smart_run_command", "smart_tools", "Run a terminal command", permissions=("process_control", "filesystem"), capabilities=("terminal.execute",), risk_level="high", approval_policy="operator"),
    "smart_grep": ToolContract("smart_grep", "smart_tools", "Search files with regex", ("filesystem",), risk_level="low"),
    "smart_find_files": ToolContract("smart_find_files", "smart_tools", "Find files by pattern", ("filesystem",), risk_level="low"),
    "smart_todo": ToolContract("smart_todo", "smart_tools", "Manage the to-do list", ("filesystem",), risk_level="low"),
    "smart_summarize": ToolContract("smart_summarize", "smart_tools", "Summarize text using AI", (), risk_level="low"),
}



def get_tool_contract(action: str) -> ToolContract | None:
    return BUILTIN_TOOL_CONTRACTS.get(str(action or "").strip())


def list_builtin_tool_contracts() -> list[dict]:
    return [contract.as_dict() for contract in BUILTIN_TOOL_CONTRACTS.values()]
