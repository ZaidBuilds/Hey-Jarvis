"""Startup helpers for dashboard launch and Ollama bootstrap."""

from __future__ import annotations

import os
import shutil
import subprocess
import time
import urllib.request
import webbrowser
from pathlib import Path


DEFAULT_DASHBOARD_HOST = os.getenv("JARVIS_DASHBOARD_HOST", "localhost").strip() or "localhost"
DEFAULT_DASHBOARD_PORT = int((os.getenv("JARVIS_DASHBOARD_PORT", "8000").strip() or "8000"))
DEFAULT_OLLAMA_STARTUP_TIMEOUT = float((os.getenv("JARVIS_OLLAMA_STARTUP_TIMEOUT", "45").strip() or "45"))


def build_dashboard_url(host: str = DEFAULT_DASHBOARD_HOST, port: int = DEFAULT_DASHBOARD_PORT) -> str:
    normalized_host = str(host or DEFAULT_DASHBOARD_HOST).strip() or DEFAULT_DASHBOARD_HOST
    normalized_port = int(port or DEFAULT_DASHBOARD_PORT)
    return f"http://{normalized_host}:{normalized_port}/index.html"


def wait_for_http_ready(url: str, timeout: float = 20.0, interval: float = 0.25) -> bool:
    deadline = time.time() + max(timeout, 0.0)
    while time.time() <= deadline:
        try:
            with urllib.request.urlopen(url, timeout=max(1.0, interval + 0.5)) as response:
                status = getattr(response, "status", 200)
                if 200 <= status < 500:
                    return True
        except Exception:
            time.sleep(interval)
    return False


def _detached_popen_kwargs(*, hide_console: bool = False) -> dict[str, object]:
    kwargs: dict[str, object] = {
        "stdin": subprocess.DEVNULL,
        "stdout": subprocess.DEVNULL,
        "stderr": subprocess.DEVNULL,
    }

    if os.name == "nt":
        flags = 0
        flags |= getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)
        flags |= getattr(subprocess, "DETACHED_PROCESS", 0)
        if hide_console:
            flags |= getattr(subprocess, "CREATE_NO_WINDOW", 0)
        if flags:
            kwargs["creationflags"] = flags
    else:
        kwargs["start_new_session"] = True

    return kwargs


def _unique_existing_paths(candidates: list[str]) -> list[str]:
    existing: list[str] = []
    seen = set()
    for candidate in candidates:
        if not candidate:
            continue
        path = str(candidate).strip()
        if not path or path in seen:
            continue
        if os.path.exists(path):
            seen.add(path)
            existing.append(path)
    return existing


def get_edge_launch_candidates() -> list[str]:
    candidates: list[str] = []
    for executable in ("msedge.exe", "msedge"):
        resolved = shutil.which(executable)
        if resolved:
            candidates.append(resolved)

    windows_roots = [
        os.getenv("PROGRAMFILES"),
        os.getenv("PROGRAMFILES(X86)"),
        os.getenv("LOCALAPPDATA"),
    ]
    for root in windows_roots:
        if not root:
            continue
        candidates.append(str(Path(root) / "Microsoft" / "Edge" / "Application" / "msedge.exe"))
        candidates.append(str(Path(root) / "Programs" / "Microsoft" / "Edge" / "Application" / "msedge.exe"))

    return _unique_existing_paths(candidates)


def launch_dashboard_window(url: str) -> dict[str, object]:
    errors: list[str] = []

    if os.name == "nt":
        for edge_executable in get_edge_launch_candidates():
            try:
                subprocess.Popen(
                    [edge_executable, f"--app={url}"],
                    **_detached_popen_kwargs(),
                )
                return {"ok": True, "method": "edge_app", "target": edge_executable}
            except Exception as exc:
                errors.append(f"{edge_executable}: {exc}")

        try:
            os.startfile(url)  # type: ignore[attr-defined]
            return {"ok": True, "method": "startfile", "target": url}
        except Exception as exc:
            errors.append(f"startfile: {exc}")

    try:
        opened = webbrowser.open(url, new=1)
        if opened:
            return {"ok": True, "method": "webbrowser", "target": url}
        errors.append("webbrowser.open returned False")
    except Exception as exc:
        errors.append(f"webbrowser: {exc}")

    return {"ok": False, "method": "failed", "target": url, "errors": errors}


def _ollama_health_url(base_url: str) -> str:
    return f"{base_url.rstrip('/')}/api/tags"


def is_ollama_running(base_url: str, timeout: float = 1.5) -> bool:
    try:
        with urllib.request.urlopen(_ollama_health_url(base_url), timeout=timeout) as response:
            return getattr(response, "status", 200) == 200
    except Exception:
        return False


def get_ollama_launch_specs() -> list[dict[str, object]]:
    specs: list[dict[str, object]] = []
    seen = set()

    def _add(method: str, command: list[str], hide_console: bool) -> None:
        key = tuple(command)
        if not command or key in seen:
            return
        seen.add(key)
        specs.append(
            {
                "method": method,
                "command": command,
                "hide_console": hide_console,
            }
        )

    if os.name == "nt":
        local_app_data = os.getenv("LOCALAPPDATA", "").strip()
        if local_app_data:
            app_root = Path(local_app_data) / "Programs" / "Ollama"
            app_executable = app_root / "Ollama app.exe"
            cli_executable = app_root / "ollama.exe"
            if app_executable.exists():
                _add("ollama_app", [str(app_executable)], False)
            if cli_executable.exists():
                _add("ollama_serve", [str(cli_executable), "serve"], True)

    cli = shutil.which("ollama")
    if cli:
        _add("ollama_serve", [cli, "serve"], os.name == "nt")

    return specs


def ensure_ollama_running(
    *,
    ai_backend: str,
    base_url: str,
    auto_start: bool = True,
    wait_timeout: float = DEFAULT_OLLAMA_STARTUP_TIMEOUT,
) -> dict[str, object]:
    backend = str(ai_backend or "").strip().lower()
    if backend not in {"ollama", "gemma4"}:
        return {"ok": True, "action": "skipped", "reason": "backend_not_local_ollama"}

    if not auto_start:
        return {"ok": True, "action": "skipped", "reason": "auto_start_disabled"}

    if is_ollama_running(base_url):
        return {"ok": True, "action": "already_running", "base_url": base_url}

    specs = get_ollama_launch_specs()
    if not specs:
        return {"ok": False, "action": "failed", "reason": "ollama_not_installed", "base_url": base_url}

    errors: list[str] = []
    for spec in specs:
        command = [str(part) for part in spec["command"]]
        try:
            subprocess.Popen(
                command,
                **_detached_popen_kwargs(hide_console=bool(spec.get("hide_console"))),
            )
            if wait_for_http_ready(_ollama_health_url(base_url), timeout=wait_timeout, interval=0.5):
                return {
                    "ok": True,
                    "action": "started",
                    "method": spec["method"],
                    "command": command,
                    "base_url": base_url,
                }
            errors.append(f"{spec['method']}: launched but API did not become ready")
        except Exception as exc:
            errors.append(f"{spec['method']}: {exc}")

    return {
        "ok": False,
        "action": "failed",
        "reason": "launch_failed",
        "errors": errors,
        "base_url": base_url,
    }
