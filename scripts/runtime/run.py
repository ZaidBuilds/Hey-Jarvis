"""
Normalized JARVIS launcher.

Modes:
- dashboard: start the desktop dashboard runtime
- service:   start the headless local API/service runtime
- verify:    run setup verification for a chosen runtime
"""
import argparse
import os
import sys


PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SRC_PATH = os.path.join(PROJECT_ROOT, "src")
if SRC_PATH not in sys.path:
    sys.path.insert(0, SRC_PATH)
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)


def _enter_project_root():
    if os.getcwd() != PROJECT_ROOT:
        os.chdir(PROJECT_ROOT)


def _configure_console():
    if sys.platform != "win32":
        return
    try:
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    except AttributeError:
        import io
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
        sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding="utf-8")


def _env_flag(name: str, default: str = "1") -> bool:
    return os.getenv(name, default).strip().lower() in {"1", "true", "yes", "on"}


def _ensure_local_ai_backend():
    from jarvis.config import AI_MODEL, OLLAMA_URL
    from jarvis.services.startup import ensure_ollama_running

    result = ensure_ollama_running(
        ai_backend=AI_MODEL,
        base_url=OLLAMA_URL,
        auto_start=_env_flag("JARVIS_AUTO_START_OLLAMA", "1"),
    )

    action = result.get("action")
    if action == "started":
        method = result.get("method", "unknown")
        print(f"Started Ollama automatically via {method}.")
    elif action == "already_running":
        print("Ollama is already running.")
    elif not result.get("ok", False):
        reason = result.get("reason", "launch_failed")
        errors = result.get("errors", [])
        detail = f" ({'; '.join(errors)})" if errors else ""
        print(f"Warning: could not auto-start Ollama [{reason}]{detail}")


def _build_parser():
    parser = argparse.ArgumentParser(description="JARVIS runtime launcher")
    parser.add_argument(
        "mode_arg",
        nargs="?",
        choices=("dashboard", "service", "verify"),
        help="optional positional mode for parity with Start.bat",
    )
    parser.add_argument(
        "--mode",
        choices=("dashboard", "service", "verify"),
        default=os.getenv("JARVIS_RUN_MODE", "dashboard").strip().lower() or "dashboard",
        help="runtime mode to start",
    )
    parser.add_argument(
        "--verify-mode",
        choices=("dashboard", "service", "all"),
        default="dashboard",
        help="verification target when --mode verify is used",
    )
    parser.add_argument(
        "--api-host",
        default=os.getenv("JARVIS_LOCAL_API_HOST", "").strip(),
        help="override the local API bind host for service mode",
    )
    parser.add_argument(
        "--api-port",
        type=int,
        default=int(os.getenv("JARVIS_LOCAL_API_PORT", "8123").strip() or "8123"),
        help="override the local API bind port for service mode",
    )
    return parser


def main(argv=None):
    _enter_project_root()
    _configure_console()
    parser = _build_parser()
    args = parser.parse_args(argv)
    if args.mode_arg:
        args.mode = args.mode_arg

    if args.mode == "dashboard":
        os.environ.pop("JARVIS_SERVICE_MODE", None)
        _ensure_local_ai_backend()
        from jarvis.main import start

        print("Starting Jarvis dashboard mode...")
        start()
        return 0

    if args.mode == "service":
        os.environ["JARVIS_SERVICE_MODE"] = "true"
        os.environ.setdefault("JARVIS_VOICE_MODE", "offline")
        if args.api_host:
            os.environ["JARVIS_LOCAL_API_HOST"] = args.api_host
        if args.api_port:
            os.environ["JARVIS_LOCAL_API_PORT"] = str(args.api_port)
        _ensure_local_ai_backend()
        from jarvis.services.voice_service import start

        print("Starting Jarvis service mode...")
        start()
        return 0

    from scripts.runtime import verify_setup as verify_setup_script
    verify_args = ["--mode", args.verify_mode]
    if args.api_host:
        verify_args.extend(["--api-host", args.api_host])
    if args.api_port:
        verify_args.extend(["--api-port", str(args.api_port)])
    return verify_setup_script.main(verify_args)


if __name__ == "__main__":
    raise SystemExit(main())
