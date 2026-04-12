"""
Path helpers for user-scoped Jarvis state.
"""

from __future__ import annotations

import os
import tempfile


def _ensure_dir(path: str, *, require_write: bool = False) -> bool:
    try:
        os.makedirs(path, exist_ok=True)
    except OSError:
        return False
    if not require_write:
        return True

    probe_path = None
    try:
        fd, probe_path = tempfile.mkstemp(prefix=".jarvis_write_test_", dir=path)
        os.close(fd)
        return True
    except OSError:
        return False
    finally:
        if probe_path:
            try:
                os.unlink(probe_path)
            except OSError:
                pass


def get_jarvis_user_home() -> str:
    configured = os.getenv("JARVIS_USER_HOME", "").strip()
    candidates = [
        configured,
        os.path.join(os.path.expanduser("~"), ".jarvis"),
        os.path.join(os.getcwd(), "data", "user_home"),
        os.path.join("/tmp", "jarvis_user_home"),
    ]
    for candidate in candidates:
        clean = str(candidate or "").strip()
        if clean and _ensure_dir(clean, require_write=True):
            return clean
    raise OSError("unable_to_resolve_jarvis_user_home")


def get_runtime_state_dir() -> str:
    configured = os.getenv("JARVIS_RUNTIME_DIR", "").strip()
    try:
        user_home = get_jarvis_user_home()
    except OSError:
        user_home = ""

    candidates = [
        configured,
        os.path.join(os.getcwd(), "data", "runtime"),
        os.path.join(user_home, "runtime") if user_home else "",
        os.path.join("/tmp", "jarvis_runtime"),
    ]
    for candidate in candidates:
        clean = str(candidate or "").strip()
        if clean and _ensure_dir(clean, require_write=True):
            return clean
    raise OSError("unable_to_resolve_jarvis_runtime_dir")
