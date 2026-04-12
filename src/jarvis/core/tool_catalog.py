"""
Static tool metadata plus dynamic plugin catalog for runtime surfaces.
"""

from __future__ import annotations

from jarvis.plugins.registry import initialize_plugins, list_plugins
from jarvis.core.tool_contracts import list_builtin_tool_contracts
from jarvis.tools.registry import list_registered_tools


BUILTIN_TOOL_GROUPS = [
    {
        "id": "system_control",
        "name": "System Control",
        "category": "system",
        "actions": ["system_info", "battery_status", "cpu_usage", "ram_usage", "current_time", "current_date", "ip_address", "calculate"],
        "permissions": ["system_metrics"],
    },
    {
        "id": "media_control",
        "name": "Media Control",
        "category": "device",
        "actions": ["volume_up", "volume_down", "volume_mute", "volume_unmute", "set_volume"],
        "permissions": ["desktop_automation"],
    },
    {
        "id": "display_control",
        "name": "Display Control",
        "category": "device",
        "actions": ["brightness_up", "brightness_down", "set_brightness", "take_screenshot"],
        "permissions": ["desktop_automation", "display_control"],
    },
    {
        "id": "applications",
        "name": "App and Window Control",
        "category": "desktop",
        "actions": ["open_app", "close_app", "list_running_apps", "minimize_all", "close_window", "switch_window", "maximize_window"],
        "permissions": ["process_control", "desktop_automation"],
    },
    {
        "id": "files",
        "name": "Files and Folders",
        "category": "filesystem",
        "actions": ["open_folder", "list_recent_downloads", "create_folder", "smart_file_search", "save_quick_note"],
        "permissions": ["filesystem"],
    },
    {
        "id": "security_vision",
        "name": "Security and Vision",
        "category": "vision",
        "actions": ["vision_scan", "security_mode", "stop_security", "capture_snapshot", "register_face", "lock_screen"],
        "permissions": ["camera", "security"],
    },
    {
        "id": "search_and_web",
        "name": "Search and Web",
        "category": "network",
        "actions": ["search_google", "search_youtube", "daily_briefing"],
        "permissions": ["network"],
    },
    {
        "id": "automation",
        "name": "Automation",
        "category": "workflow",
        "actions": ["summarize_clipboard", "set_reminder", "execute_workflow", "close_running_app", "read_text_from_screen"],
        "permissions": ["desktop_automation", "workflow"],
    },
    {
        "id": "assistant_core",
        "name": "Assistant Core",
        "category": "assistant",
        "actions": ["clear_memory", "continuous_listening_on", "continuous_listening_off", "daily_briefing", "chat"],
        "permissions": [],
    },
    {
        "id": "power",
        "name": "Power and Session Control",
        "category": "power",
        "actions": ["shutdown", "restart", "sleep"],
        "permissions": ["power"],
    },
]


def get_tool_catalog():
    initialize_plugins()
    registered_tools = list_registered_tools()
    return {
        "builtin_groups": BUILTIN_TOOL_GROUPS,
        "builtin_contracts": list_builtin_tool_contracts(),
        "registered_tools": registered_tools,
        "plugins": list_plugins(),
    }
