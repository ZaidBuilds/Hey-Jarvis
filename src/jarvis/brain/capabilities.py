"""
Capability detection for the operator runtime.
"""

from __future__ import annotations

import importlib.util
import os
from pathlib import Path

from jarvis.config import ALLOW_NETWORK, OPERATOR_BROWSER_HEADLESS, OPERATOR_BROWSER_PROFILE_DIR


def _module_available(name: str) -> bool:
    try:
        return importlib.util.find_spec(name) is not None
    except ModuleNotFoundError:
        return False


def get_operator_capabilities():
    profile_dir = Path(OPERATOR_BROWSER_PROFILE_DIR)
    browser_available = _module_available("playwright.sync_api")
    screenshot_available = _module_available("pyautogui")
    capabilities = {
        "browser": {
            "available": browser_available,
            "driver": "playwright",
            "dom_mode": browser_available,
            "network_enabled": ALLOW_NETWORK,
            "managed_profile_dir": str(profile_dir),
            "headless": OPERATOR_BROWSER_HEADLESS,
            "fallback_screenshot": screenshot_available,
            "reason": "" if browser_available else "playwright_not_installed",
        },
        "terminal": {
            "available": True,
            "persistent_session": True,
            "read_only_auto_run": True,
            "write_requires_approval": True,
            "shell": os.environ.get("SHELL", "/bin/bash"),
        },
        "filesystem": {
            "available": True,
            "read_only_auto_run": True,
            "write_requires_approval": True,
        },
        "screenshot": {
            "available": screenshot_available,
            "reason": "" if screenshot_available else "pyautogui_not_installed",
        },
    }
    return {
        "summary": {
            "available_capabilities": sum(1 for item in capabilities.values() if item["available"]),
            "total_capabilities": len(capabilities),
        },
        "capabilities": capabilities,
    }
