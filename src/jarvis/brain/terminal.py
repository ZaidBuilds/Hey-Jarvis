"""
Persistent terminal session management for the operator runtime.
"""

from __future__ import annotations

import os
import shlex
import subprocess
import threading
import uuid


READ_ONLY_PREFIXES = (
    "pwd",
    "ls",
    "dir",
    "cat ",
    "head ",
    "tail ",
    "grep ",
    "rg ",
    "find ",
    "which ",
    "where ",
    "env",
    "printenv",
    "git status",
    "git diff",
    "git log",
    "git branch",
    "git show",
    "python --version",
    "python3 --version",
    "pip list",
    "pip show",
)

MUTATING_TOKENS = (
    " rm ",
    " mv ",
    " cp ",
    " touch ",
    " mkdir ",
    " rmdir ",
    "git add",
    "git commit",
    "git push",
    "git pull",
    "git checkout",
    "git switch",
    "git reset",
    "git clean",
    "pip install",
    "pip uninstall",
    "npm install",
    "npm uninstall",
    "apt-get ",
    "apt ",
    "yum ",
    "dnf ",
    "brew ",
    "chmod ",
    "chown ",
)


_SESSIONS = {}
_LOCK = threading.Lock()


def review_terminal_command(command: str):
    clean = str(command or "").strip()
    normalized = f" {clean.lower()} "
    requires_approval = False
    if any(token in normalized for token in MUTATING_TOKENS):
        requires_approval = True
    if ">" in clean or ">>" in clean:
        requires_approval = True
    if clean.lower().startswith("sudo "):
        requires_approval = True
    if clean.lower().startswith("cd "):
        requires_approval = False
    if any(clean.lower().startswith(prefix) for prefix in READ_ONLY_PREFIXES):
        requires_approval = False
    return {
        "command": clean,
        "requires_approval": requires_approval,
        "risk_level": "high" if requires_approval else "low",
    }


def start_terminal_session(task_id: int, cwd=None, env=None):
    session = {
        "session_id": str(uuid.uuid4()),
        "task_id": int(task_id),
        "cwd": os.path.abspath(cwd or os.getcwd()),
        "env": dict(env or {}),
    }
    with _LOCK:
        _SESSIONS[session["session_id"]] = session
    return dict(session)


def get_terminal_session(session_id: str):
    with _LOCK:
        session = _SESSIONS.get(str(session_id or "").strip())
        return dict(session) if session else None


def _update_session(session_id: str, **updates):
    with _LOCK:
        session = _SESSIONS.get(session_id)
        if not session:
            return None
        session.update(updates)
        return dict(session)


def execute_terminal_command(session_id: str, command: str, approved=False, timeout=30):
    session = get_terminal_session(session_id)
    if session is None:
        return {"ok": False, "message": "unknown_terminal_session", "data": {}}

    review = review_terminal_command(command)
    if review["requires_approval"] and not approved:
        return {
            "ok": False,
            "approval_required": True,
            "message": f"Terminal command requires approval: {command}",
            "data": {**review, "cwd": session["cwd"], "session_id": session_id},
        }

    clean = review["command"]
    if clean.lower().startswith("cd "):
        raw_target = clean[3:].strip()
        target = os.path.abspath(os.path.join(session["cwd"], os.path.expanduser(raw_target)))
        if not os.path.isdir(target):
            return {"ok": False, "message": f"Directory not found: {target}", "data": {"cwd": session["cwd"]}}
        updated = _update_session(session_id, cwd=target)
        return {"ok": True, "message": f"Changed directory to {target}.", "data": {"cwd": updated["cwd"], "session_id": session_id}}

    env = os.environ.copy()
    env.update(session["env"])
    result = subprocess.run(
        clean,
        shell=True,
        cwd=session["cwd"],
        env=env,
        capture_output=True,
        text=True,
        timeout=max(1, min(int(timeout or 30), 300)),
        check=False,
    )
    return {
        "ok": result.returncode == 0,
        "message": f"Command finished with exit code {result.returncode}.",
        "data": {
            "command": clean,
            "cwd": session["cwd"],
            "session_id": session_id,
            "stdout": result.stdout,
            "stderr": result.stderr,
            "exit_code": result.returncode,
        },
    }
