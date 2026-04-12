"""
Verify JARVIS setup for dashboard mode, service mode, or both.
"""
import argparse
import importlib
import json
import os
import sys
import urllib.request


PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)


def _enter_project_root():
    if os.getcwd() != PROJECT_ROOT:
        os.chdir(PROJECT_ROOT)


def _project_path(relative_path):
    return os.path.join(PROJECT_ROOT, relative_path)


RUNTIME_REQUIREMENTS = {
    "dashboard": {
        "imports": [
            ("eel", "Eel dashboard bridge"),
        ],
        "module_imports": [
            ("jarvis.main", "Dashboard runtime"),
            ("jarvis.core.command", "Command router"),
            ("jarvis.core.memory", "Conversation memory"),
            ("jarvis.realtime.runtime", "Realtime session runtime"),
            ("jarvis.runtime.snapshot", "Unified runtime snapshot"),
            ("jarvis.config", "Configuration"),
        ],
        "paths": [
            ("frontend/index.html", "Frontend HTML"),
            ("frontend/dashboard.js", "Frontend dashboard controller"),
            ("frontend/style.css", "Frontend styles"),
            ("scripts/runtime/run.py", "Runtime launcher implementation"),
        ],
    },
    "service": {
        "imports": [],
        "module_imports": [
            ("jarvis.service.voice_service", "Headless voice service"),
            ("jarvis.api.local_api", "Local command API"),
            ("jarvis.runtime.clients", "Companion registry helpers"),
            ("jarvis.runtime.events", "Platform event bus"),
            ("jarvis.runtime.integrations", "Integration provider registry"),
            ("jarvis.runtime.observability", "Observability helpers"),
            ("jarvis.runtime.platform", "Platform snapshot helpers"),
            ("jarvis.runtime.planner", "Planner helpers"),
            ("jarvis.runtime.proactivity", "Proactive assistant helpers"),
            ("jarvis.realtime.runtime", "Realtime session runtime"),
            ("jarvis.runtime.snapshot", "Unified runtime snapshot"),
            ("jarvis.runtime.workflows", "Workflow engine"),
            ("jarvis.core.command", "Command router"),
            ("jarvis.config", "Configuration"),
        ],
        "paths": [
            ("scripts/runtime/service_run.py", "Service launcher implementation"),
            ("scripts/runtime/run.py", "Runtime launcher implementation"),
            ("scripts/runtime/jarvis_client.py", "Authenticated client CLI implementation"),
            ("frontend/index.html", "Dashboard HTML"),
        ],
    },
}

OPTIONAL_IMPORTS = [
    ("psutil", "System metrics"),
    ("pyautogui", "Desktop automation"),
    ("pyttsx3", "Offline TTS fallback"),
    ("edge_tts", "Edge TTS neural voice"),
    ("whisper", "Whisper STT"),
    ("vosk", "Vosk wake word / STT"),
    ("pvporcupine", "Porcupine wake word"),
    ("groq", "Groq API"),
    ("google.generativeai", "Gemini API"),
    ("keyboard", "Global hotkey support"),
    ("sounddevice", "Offline microphone stream"),
    ("pyaudio", "Microphone capture"),
]


def _build_parser():
    parser = argparse.ArgumentParser(description="Verify JARVIS setup")
    parser.add_argument(
        "--mode",
        choices=("dashboard", "service", "all"),
        default="dashboard",
        help="runtime target to verify",
    )
    parser.add_argument(
        "--api-host",
        default=os.getenv("JARVIS_LOCAL_API_HOST", "").strip(),
        help="override the local API bind host for service verification",
    )
    parser.add_argument(
        "--api-port",
        type=int,
        default=int(os.getenv("JARVIS_LOCAL_API_PORT", "8123").strip() or "8123"),
        help="override the local API bind port for service verification",
    )
    return parser


def _import_module(name):
    return importlib.import_module(name)


def _print_header(title):
    print("=" * 60)
    print(title)
    print("=" * 60)
    print()


def _check_python(errors):
    print("1. Checking Python version...")
    if sys.version_info < (3, 8):
        errors.append(f"Python 3.8+ required. Found: {sys.version}")
        print(f"   ERROR Python version: {sys.version}")
    else:
        print(f"   OK Python version: {sys.version.split()[0]}")


def _check_runtime(mode, errors, warnings):
    spec = RUNTIME_REQUIREMENTS[mode]

    print(f"\n2. Checking required imports for {mode} mode...")
    for module_name, label in spec["imports"]:
        try:
            _import_module(module_name)
            print(f"   OK {label}")
        except Exception as e:
            errors.append(f"{label} missing for {mode} mode: {e}")
            print(f"   ERROR {label}: {e}")

    print(f"\n3. Checking Jarvis module imports for {mode} mode...")
    for module_name, label in spec["module_imports"]:
        try:
            _import_module(module_name)
            print(f"   OK {label}")
        except Exception as e:
            errors.append(f"{label} import failed for {mode} mode: {e}")
            print(f"   ERROR {label}: {e}")

    print(f"\n4. Checking file paths for {mode} mode...")
    for path, label in spec["paths"]:
        if os.path.exists(_project_path(path)):
            print(f"   OK {label}: {path}")
        else:
            warnings.append(f"{label} not found: {path}")
            print(f"   WARNING {label}: {path}")


def _check_optional(warnings):
    print("\n5. Checking optional dependencies...")
    for module_name, label in OPTIONAL_IMPORTS:
        try:
            _import_module(module_name)
            print(f"   OK {label}")
        except Exception as e:
            warnings.append(f"{label} unavailable: {e}")
            print(f"   WARNING {label}: {e}")


def _check_ollama(warnings):
    print("\n6. Checking Ollama connection...")
    try:
        from jarvis.config import OLLAMA_URL, OLLAMA_MODEL, AI_MODEL
        from jarvis.ai.ollama_runtime import detect_models_from_filesystem, resolve_ollama_model
        if AI_MODEL not in {"ollama", "gemma4"}:
            print(f"   INFO Using {AI_MODEL} (not a local Ollama-backed mode)")
            return

        try:
            req = urllib.request.urlopen(f"{OLLAMA_URL}/api/tags", timeout=2)
            data = json.loads(req.read().decode())
            print(f"   OK Ollama is running at {OLLAMA_URL}")
            models = [m.get("name") for m in data.get("models", [])]
            if OLLAMA_MODEL not in models:
                warning = f"Ollama model '{OLLAMA_MODEL}' not found. Run: ollama pull {OLLAMA_MODEL}"
                warnings.append(warning)
                print(f"   WARNING {warning}")
            else:
                print(f"   OK Model {OLLAMA_MODEL} installed")
            resolved, source, _ = resolve_ollama_model()
            print(f"   OK Resolved Jarvis model: {resolved} ({source})")
        except Exception as e:
            warnings.append(f"Ollama not accessible: {e}")
            print(f"   WARNING Ollama not accessible: {e}")
            installed = detect_models_from_filesystem()
            if installed:
                resolved, source, _ = resolve_ollama_model()
                print(f"   INFO Filesystem-detected local models: {', '.join(installed)}")
                print(f"   INFO Resolved Jarvis model: {resolved} ({source})")
    except Exception as e:
        warnings.append(f"Could not check Ollama: {e}")
        print(f"   WARNING Could not check Ollama: {e}")


def _check_local_api_config(api_host, api_port, errors, warnings):
    print("\n7. Checking local API boundary configuration...")
    try:
        from jarvis.services.boundary import get_api_configuration, validate_api_configuration

        config = get_api_configuration(host=api_host or None, port=api_port or None)
        print(f"   INFO Bind address: {config['base_url']}")
        print(f"   INFO Auth required: {config['auth_required']}")
        print(f"   INFO Remote clients enabled: {config['remote_clients_enabled']}")
        print(f"   INFO Trusted networks enabled: {config['trusted_networks_enabled']}")
        if config["trusted_networks"]:
            print(f"   INFO Trusted networks: {', '.join(config['trusted_networks'])}")

        try:
            validate_api_configuration(host=api_host or None, port=api_port or None)
            print("   OK API boundary configuration is valid")
        except Exception as e:
            errors.append(str(e))
            print(f"   ERROR {e}")

        if config["loopback_only"] and not config["token_configured"]:
            warnings.append("Loopback API is running without a token; local clients are unauthenticated.")
            print("   WARNING Loopback API token is not configured")
    except Exception as e:
        warnings.append(f"Could not validate local API boundary config: {e}")
        print(f"   WARNING Could not validate local API boundary config: {e}")


def _print_summary(mode, errors, warnings):
    print("\n" + "=" * 60)
    print("SUMMARY")
    print("=" * 60)

    if errors:
        print(f"\nERRORS ({len(errors)}):")
        for error in errors:
            print(f"   - {error}")
        print("\nPlease fix these errors before running Jarvis.")
    else:
        print("\nNo critical errors!")

    if warnings:
        print(f"\nWARNINGS ({len(warnings)}):")
        for warning in warnings:
            print(f"   - {warning}")
        print("\nWarnings are non-critical. Some features may be limited.")

    if not errors:
        print("\nJARVIS is ready for the selected runtime.")
        if mode == "dashboard":
            print("   Run: .\\Start.bat")
            print("   Or:  python -m jarvis")
        elif mode == "service":
            print("   Run: .\\Start.bat service")
            print("   Or:  python -m jarvis --mode service")
        else:
            print("   Run: .\\Start.bat verify --verify-mode all")
            print("   Or:  python -m jarvis --mode verify --verify-mode all")
    else:
        print("\nPlease fix errors before running.")

    print("=" * 60)


def main(argv=None):
    _enter_project_root()
    args = _build_parser().parse_args(argv)
    if args.api_host:
        os.environ["JARVIS_LOCAL_API_HOST"] = args.api_host
    if args.api_port:
        os.environ["JARVIS_LOCAL_API_PORT"] = str(args.api_port)
    errors = []
    warnings = []

    _print_header(f"JARVIS SETUP VERIFICATION ({args.mode.upper()} MODE)")
    _check_python(errors)

    modes = ("dashboard", "service") if args.mode == "all" else (args.mode,)
    for mode in modes:
        print(f"\n--- Verifying {mode} runtime ---")
        _check_runtime(mode, errors, warnings)

    _check_optional(warnings)
    _check_ollama(warnings)
    _check_local_api_config(args.api_host, args.api_port, errors, warnings)
    _print_summary(args.mode, errors, warnings)
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())

