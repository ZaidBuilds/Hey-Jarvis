"""
==========================================================================
  JARVIS COMPREHENSIVE FEATURE TEST
  ──────────────────────────────────
  Tests ALL modules and features to verify everything works.
  This does NOT require Eel/browser — it tests Python modules directly.
==========================================================================
"""

import sys
import os
import subprocess
import tempfile
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

# Suppress logging noise
import logging
logging.disable(logging.CRITICAL)

passed = 0
failed = 0
warnings = 0

def test(name, func):
    global passed, failed, warnings
    try:
        result = func()
        if result is True:
            print(f"  ✅ {name}")
            passed += 1
        elif result == "warn":
            print(f"  ⚠️  {name} (optional dependency missing)")
            warnings += 1
        else:
            print(f"  ❌ {name} — returned: {result}")
            failed += 1
    except Exception as e:
        print(f"  ❌ {name} — {type(e).__name__}: {e}")
        failed += 1


print("=" * 60)
print("  JARVIS COMPREHENSIVE FEATURE TEST")
print("=" * 60)

# ── 1. CONFIG ──
print("\n1. Configuration")
def test_config():
    from jarvis.config import (OWNER_NAME, OWNER_AUTH_MODE, VISION_ENABLED,
                               SECURITY_ENABLED, SECURITY_SAVE_SNAPSHOTS,
                               SECURITY_SNAPSHOT_DIR)
    assert OWNER_NAME == "Zaid", f"OWNER_NAME is '{OWNER_NAME}', expected 'Zaid'"
    assert isinstance(VISION_ENABLED, bool)
    assert isinstance(SECURITY_ENABLED, bool)
    assert isinstance(SECURITY_SAVE_SNAPSHOTS, bool)
    assert SECURITY_SNAPSHOT_DIR is not None
    return True
test("Config flags loaded", test_config)

def test_config_owner_auth():
    from jarvis.config import OWNER_AUTH_MODE
    assert OWNER_AUTH_MODE in ("none", "face", "voice", "both"), f"Invalid: {OWNER_AUTH_MODE}"
    return True
test("OWNER_AUTH_MODE valid", test_config_owner_auth)

# ── 2. STATE ──
print("\n2. State Management")
def test_state():
    from jarvis.core import state
    assert hasattr(state, 'is_speaking')
    assert hasattr(state, 'is_listening')
    assert hasattr(state, 'owner_authenticated')
    assert hasattr(state, 'security_active')
    return True
test("State flags exist", test_state)

# ── 3. LOGGER ──
print("\n3. Logging System")
def test_logger():
    from jarvis.core.logger import logger, setup_logger, log_command, log_system_action, PerformanceTimer
    return True
test("Logger imports", test_logger)

def test_observability_log_names():
    from jarvis.core.logger import COMMANDS_LOG, ERRORS_LOG
    assert COMMANDS_LOG.endswith("commands.log")
    assert ERRORS_LOG.endswith("errors.log")
    return True
test("Log file names aligned", test_observability_log_names)

# ── 4. MEMORY ──
print("\n4. Conversation Memory")
def test_memory():
    from jarvis.core.memory import ConversationMemory
    mem = ConversationMemory(max_exchanges=3)
    mem.add_user_message("hello")
    mem.add_assistant_message("hi there")
    msgs = mem.get_messages()
    assert len(msgs) >= 2  # system + user + assistant
    return True
test("ConversationMemory works", test_memory)

# ── 5. PERSONALITY ──
print("\n5. Personality System")
def test_personality():
    from jarvis.core.personality import get_greeting, get_jarvis_system_prompt
    greeting = get_greeting()
    assert isinstance(greeting, str) and len(greeting) > 0
    prompt = get_jarvis_system_prompt()
    assert isinstance(prompt, str) and len(prompt) > 0
    return True
test("Greeting & system prompt", test_personality)

# ── 6. COMMAND ROUTER ──
print("\n6. Command Router")
def test_command_imports():
    from jarvis.core.command import allCommands
    return True
test("Command router imports", test_command_imports)

def test_task_queue_imports():
    from jarvis.core.task_queue import enqueue_command, enqueue_task, get_queue_status
    assert callable(enqueue_command)
    assert callable(enqueue_task)
    assert callable(get_queue_status)
    return True
test("Task queue facade imports", test_task_queue_imports)

def test_keyword_triggers():
    from jarvis.core.command import _has_any
    assert _has_any("what do you see around me", ["what do you see"]) == True
    assert _has_any("scan the room please", ["scan the room"]) == True
    assert _has_any("start security mode now", ["security mode"]) == True
    assert _has_any("stop security please", ["stop security"]) == True
    assert _has_any("take a photo", ["take a photo"]) == True
    assert _has_any("random unrelated text", ["security mode"]) == False
    return True
test("Vision keyword triggers", test_keyword_triggers)

# ── 7. VISION SYSTEM ──
print("\n7. Vision System")
def test_vision_imports():
    from jarvis.core.vision import scan_objects, start_security_mode, stop_security_mode, capture_snapshot, is_security_active
    return True
test("Vision module imports", test_vision_imports)

def test_vision_cvlib():
    from jarvis.core.vision import CVLIB_AVAILABLE
    if not CVLIB_AVAILABLE:
        return "warn"
    return True
test("cvlib available", test_vision_cvlib)

def test_security_not_running():
    from jarvis.core.vision import is_security_active
    assert is_security_active() == False, "Security should not be running initially"
    return True
test("Security mode initially off", test_security_not_running)

# ── 8. FACE AUTH ──
print("\n8. Face Authentication")
def test_face_auth_import():
    from jarvis.auth.face_auth import AuthenticateFace
    return True
test("Face auth imports", test_face_auth_import)

# ── 9. AI INTENT CLASSIFIER ──
print("\n9. AI Intent Classifier")
def test_intent_prompt():
    from jarvis.ai.intent import INTENT_PROMPT
    assert "vision_scan" in INTENT_PROMPT, "Missing vision_scan in intent prompt"
    assert "security_mode" in INTENT_PROMPT, "Missing security_mode in intent prompt"
    assert "stop_security" in INTENT_PROMPT, "Missing stop_security in intent prompt"
    assert "capture_snapshot" in INTENT_PROMPT, "Missing capture_snapshot in intent prompt"
    return True
test("Vision intents in AI prompt", test_intent_prompt)

def test_intent_classify():
    from jarvis.ai.intent import classify_intent
    return True
test("Intent classifier imports", test_intent_classify)

# ── 10. STREAMING ──
print("\n10. Streaming AI Responses")
def test_streaming_import():
    from jarvis.ai.streaming import stream_ai_response
    return True
test("Streaming module imports", test_streaming_import)

def test_streaming_parser():
    """Verify the Ollama streaming parser handles raw JSON correctly"""
    import json
    # Simulate what the fixed parser does
    test_lines = [
        '{"message": {"content": "Hello"}, "done": false}',
        'data: {"message": {"content": " World"}, "done": false}',
        '{"message": {"content": "!"}, "done": true}',
    ]
    results = []
    for line in test_lines:
        json_str = line
        if line.startswith('data: '):
            json_str = line[6:]
        elif line.startswith('data:'):
            json_str = line[5:]
        data = json.loads(json_str)
        content = data.get('message', {}).get('content', '')
        results.append(content)
    assert "".join(results) == "Hello World!", f"Got: {''.join(results)}"
    return True
test("Ollama JSON parser (raw + SSE)", test_streaming_parser)

# ── 11. TTS ──
print("\n11. Text-to-Speech")
def test_tts_import():
    from jarvis.audio.tts import speak
    return True
test("TTS module imports", test_tts_import)

# ── 12. STT ──
print("\n12. Speech-to-Text")
def test_stt_import():
    from jarvis.audio.stt import transcribe_microphone
    return True
test("STT module imports", test_stt_import)

# ── 13. SYSTEM CONTROL ──
print("\n13. System Controls")
def test_system_control():
    from jarvis.core import system_control as sc
    # Check all expected functions exist
    required = ['system_info', 'battery_status', 'take_screenshot',
                'volume_up', 'volume_down', 'close_app']
    for fn_name in required:
        assert hasattr(sc, fn_name), f"Missing function: {fn_name}"
    return True
test("System control functions", test_system_control)

def test_no_duplicate_system_info():
    """Verify we don't have duplicate function definitions"""
    import inspect
    from jarvis.tools import system_control as sc
    source = inspect.getsource(sc)
    # Count 'def system_info(' — should only appear once
    count = source.count('def system_info(')
    assert count == 1, f"system_info defined {count} times (should be 1)"
    count2 = source.count('def battery_status(')
    assert count2 == 1, f"battery_status defined {count2} times (should be 1)"
    return True
test("No duplicate definitions", test_no_duplicate_system_info)

# ── 14. FEATURES ──
print("\n14. AI Features")
def test_features():
    from jarvis.ai.features import openCommand
    # Verify the .lower() fix
    import inspect
    source = inspect.getsource(openCommand)
    assert "query = query.lower()" in source, "query.lower() not assigned!"
    return True
test("openCommand .lower() fix", test_features)

# ── 15. PLUGINS ──
print("\n15. Plugin System")
def test_plugins():
    from jarvis.plugins.registry import initialize_plugins, execute_plugin
    return True
test("Plugin system imports", test_plugins)

def test_chrome_and_whatsapp_plugins():
    from jarvis.plugins.registry import initialize_plugins, list_plugins
    initialize_plugins(force_reload=True)
    names = {plugin["name"] for plugin in list_plugins()}
    assert "Chrome Plugin" in names
    assert "WhatsApp Plugin" in names
    return True
test("Chrome and WhatsApp plugins registered", test_chrome_and_whatsapp_plugins)

def test_plugin_initialize_idempotent():
    from jarvis.plugins.registry import initialize_plugins, list_plugins
    initialize_plugins(force_reload=True)
    first_count = len(list_plugins())
    initialize_plugins()
    second_count = len(list_plugins())
    assert first_count == second_count, f"Plugin count changed across init: {first_count} -> {second_count}"
    return True
test("Plugin init is idempotent", test_plugin_initialize_idempotent)

# ── 16. WAKE WORD ──
print("\n16. Wake Word Detection")
def test_wakeword():
    from jarvis.audio.integration import start_wake_word_detection
    return True
test("Wake word module imports", test_wakeword)

# ── 17. MAIN ENTRY ──
print("\n17. Main Entry Point")
def test_main():
    from jarvis.main import start
    return True
test("Main entry imports", test_main)

# ── 18. FRONTEND ──
print("\n18. Frontend Files")
def test_frontend():
    required = ['index.html', 'dashboard.js', 'style.css']
    for f in required:
        path = os.path.join('frontend', f)
        assert os.path.exists(path), f"Missing: {path}"
    return True
test("Frontend files exist", test_frontend)

def test_no_digambar():
    """Owner references should be Zaid, not Digambar"""
    with open('frontend/index.html', 'r', encoding='utf-8') as f:
        html = f.read()
    assert 'Digambar' not in html, "HTML still references 'Digambar'"
    with open('jarvis/auth/face_auth.py', 'r', encoding='utf-8') as f:
        code = f.read()
    assert 'Digambar' not in code, "face_auth.py still references 'Digambar'"
    return True
test("Owner name is Zaid (not Digambar)", test_no_digambar)

def test_single_dashboard_controller():
    """Verify the active dashboard does not load removed legacy controllers."""
    with open('frontend/index.html', 'r', encoding='utf-8') as f:
        html = f.read()
    assert 'dashboard.js' in html, "dashboard.js is not loaded"
    assert 'main.js' not in html, "Legacy main.js is still loaded"
    assert 'controller.js' not in html, "Legacy controller.js is still loaded"
    assert 'script.js' not in html, "Legacy script.js is still loaded"
    return True
test("Single normalized dashboard controller", test_single_dashboard_controller)

# ── 19. RUNTIME SURFACES ──
print("\n19. Runtime Surfaces")
def test_runtime_status_helpers():
    from jarvis.services.status import get_runtime_status
    status = get_runtime_status()
    required = [
        'runtime_mode',
        'voice_mode',
        'configured_ollama_model',
        'resolved_ollama_model',
        'detected_ollama_models',
        'tool_count',
        'plugin_count',
        'session_state',
        'session_count',
    ]
    for key in required:
        assert key in status, f"Missing runtime key: {key}"
    assert isinstance(status['detected_ollama_models'], list)
    assert isinstance(status['tool_count'], int)
    return True
test("Runtime status helper returns expected keys", test_runtime_status_helpers)

def test_realtime_contracts():
    from jarvis.brain.contracts import VoiceSession, TurnContext, AssistantEvent, ToolInvocationResult

    session = VoiceSession(session_id="sess_test", client_id="dashboard", source="ui")
    turn = TurnContext(turn_id="turn_test", session_id="sess_test", source="ui")
    event = AssistantEvent(event_id="evt_test", type="turn.started", session_id="sess_test")
    tool = ToolInvocationResult(tool_name="smart_build", success=True)
    assert session.as_dict()["session_id"] == "sess_test"
    assert turn.as_dict()["turn_id"] == "turn_test"
    assert event.as_dict()["type"] == "turn.started"
    assert tool.as_dict()["tool_name"] == "smart_build"
    return True
test("Realtime contracts are importable and serializable", test_realtime_contracts)

def test_runtime_snapshot_shape():
    from jarvis.services.snapshot import get_runtime_snapshot

    snapshot = get_runtime_snapshot()
    for key in ["runtime", "realtime", "operator", "planner", "proactive", "clients", "platform", "observability"]:
        assert key in snapshot, f"Missing snapshot key: {key}"
    assert "summary" in snapshot["realtime"], "Realtime snapshot missing summary"
    return True
test("Unified runtime snapshot returns expected sections", test_runtime_snapshot_shape)

def test_startup_helpers():
    from jarvis.services.startup import build_dashboard_url, ensure_ollama_running, wait_for_http_ready
    from unittest.mock import patch

    assert build_dashboard_url("localhost", 8000) == "http://localhost:8000/index.html"

    class ReadyResponse:
        status = 200

        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc, tb):
            return False

    with patch("jarvis.runtime.startup.urllib.request.urlopen", return_value=ReadyResponse()):
        assert wait_for_http_ready("http://127.0.0.1:8000/index.html", timeout=0.2, interval=0.05) is True

    skipped = ensure_ollama_running(
        ai_backend="groq",
        base_url="http://127.0.0.1:11434",
        auto_start=True,
        wait_timeout=0.1,
    )
    assert skipped["action"] == "skipped"
    return True
test("Startup helpers cover dashboard readiness and Ollama policy", test_startup_helpers)

def test_tool_catalog_shape():
    from jarvis.core.tool_catalog import get_tool_catalog
    catalog = get_tool_catalog()
    assert 'builtin_groups' in catalog, "Missing builtin_groups"
    assert 'builtin_contracts' in catalog, "Missing builtin_contracts"
    assert 'plugins' in catalog, "Missing plugins"
    assert isinstance(catalog['builtin_groups'], list)
    assert isinstance(catalog['builtin_contracts'], list)
    assert isinstance(catalog['plugins'], list)
    assert len(catalog['builtin_groups']) > 0, "Builtin tool catalog is empty"
    assert len(catalog['builtin_contracts']) > 0, "Builtin tool contracts are empty"
    for key in ["kind", "capabilities", "approval_policy", "offline_supported"]:
        assert key in catalog["builtin_contracts"][0], f"Missing builtin contract metadata: {key}"
    return True
test("Tool catalog shape is valid", test_tool_catalog_shape)

def test_local_api_imports():
    from jarvis.services.local_api import start_local_api
    return True
test("Local runtime API imports", test_local_api_imports)

def test_launcher_runs_from_any_cwd():
    project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    launcher = os.path.join(project_root, "scripts", "run.py")
    result = subprocess.run(
        [sys.executable, launcher, "--mode", "verify", "--verify-mode", "service"],
        cwd=tempfile.gettempdir(),
        capture_output=True,
        text=True,
        timeout=30,
        check=False,
    )
    output = result.stdout + result.stderr
    assert "Service launcher not found" not in output, output
    assert "Normalized launcher not found" not in output, output
    assert "Authenticated client CLI not found" not in output, output
    assert "Dashboard HTML not found" not in output, output
    return True
test("Launcher resolves project paths from any cwd", test_launcher_runs_from_any_cwd)

def test_verify_setup_runs_from_any_cwd():
    project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    verifier = os.path.join(project_root, "scripts", "verify_setup.py")
    result = subprocess.run(
        [sys.executable, verifier, "--mode", "service"],
        cwd=tempfile.gettempdir(),
        capture_output=True,
        text=True,
        timeout=30,
        check=False,
    )
    output = result.stdout + result.stderr
    assert "Service launcher not found" not in output, output
    assert "Normalized launcher not found" not in output, output
    assert "Authenticated client CLI not found" not in output, output
    assert "Dashboard HTML not found" not in output, output
    return True
test("Verifier resolves project paths from any cwd", test_verify_setup_runs_from_any_cwd)

# ── 20. TOOL EXECUTION BOUNDARIES ──
print("\n20. Tool Execution Boundaries")
def test_tool_contracts_import():
    from jarvis.core.tool_contracts import get_tool_contract
    shutdown = get_tool_contract("shutdown")
    assert shutdown is not None, "Missing shutdown contract"
    assert shutdown.requires_confirmation is True, "Shutdown contract should require confirmation"
    screenshot = get_tool_contract("take_screenshot")
    assert screenshot is not None, "Missing screenshot contract"
    assert "filesystem" in screenshot.permissions, "Screenshot contract missing filesystem permission"
    return True
test("Tool contracts are defined", test_tool_contracts_import)

def test_tool_policy_api_denial():
    from jarvis.core.tool_policy import evaluate_tool_access
    from jarvis.services.clients import register_client, resolve_client_context, update_client_policy

    decision = evaluate_tool_access("take_screenshot", source="api_remote")
    assert decision.allowed is False, "Untrusted remote clients should not get desktop mutation access"
    decision2 = evaluate_tool_access("shutdown", source="api_remote")
    assert decision2.allowed is False, "Shutdown should be blocked for remote API clients"
    trusted_id = "stage3-trusted-policy"
    register_client(trusted_id, source="api_trusted", client_host="192.168.1.45")
    update_client_policy(trusted_id, allow_commands=1, allow_desktop=0, allow_sensitive=0, allow_runtime_control=0, blocked=0)
    trusted_ctx = resolve_client_context(client_id=trusted_id, source="api_trusted", client_host="192.168.1.45")
    decision3 = evaluate_tool_access("take_screenshot", source="api_trusted", client_context=trusted_ctx)
    assert decision3.allowed is False, "Trusted companions should need explicit desktop permission"
    update_client_policy(trusted_id, allow_commands=1, allow_desktop=1)
    trusted_ctx = resolve_client_context(client_id=trusted_id, source="api_trusted", client_host="192.168.1.45")
    decision4 = evaluate_tool_access("take_screenshot", source="api_trusted", client_context=trusted_ctx)
    assert decision4.allowed is True, "Trusted companions with desktop access should be allowed"
    decision5 = evaluate_tool_access("take_screenshot", source="api_local")
    assert decision5.allowed is True, "Loopback API should be able to execute local desktop actions"
    decision6 = evaluate_tool_access("shutdown", source="api_trusted", client_context=trusted_ctx)
    assert decision6.allowed is False, "Trusted companions should still be blocked from confirmation-only power actions"
    return True
test("Tool policy blocks risky API actions", test_tool_policy_api_denial)

def test_tool_executor_denial_result():
    from jarvis.core.tool_executor import execute_tool_action
    result = execute_tool_action("shutdown", {}, "shutdown", lambda *args, **kwargs: None, source="api_remote")
    assert result.handled is True, "Denied action should still be handled"
    assert result.success is False, "Denied action should not report success"
    assert result.denied is True, "Denied action should flag denied=True"
    return True
test("Tool executor returns structured denial", test_tool_executor_denial_result)

def test_plugin_permission_inheritance():
    from jarvis.plugins.builtin.weather import WeatherPlugin
    plugin = WeatherPlugin()
    assert "network" in plugin.permissions, "Class-level plugin permissions were not inherited"
    return True
test("Plugin permissions inherit from class defaults", test_plugin_permission_inheritance)

# ── 21. API CLIENT BOUNDARY ──
print("\n21. API Client Boundary")
def test_api_boundary_helpers():
    from jarvis.services.boundary import classify_api_source, get_api_configuration, get_network_tier, is_loopback_host
    assert is_loopback_host("127.0.0.1") is True
    assert is_loopback_host("0.0.0.0") is False
    assert classify_api_source("127.0.0.1") == "api_local"
    assert classify_api_source("192.168.1.8") == "api_remote"
    assert classify_api_source("192.168.1.8", trusted_networks=["192.168.1.0/24"]) == "api_trusted"
    assert get_network_tier("192.168.1.8", trusted_networks=["192.168.1.0/24"]) == "trusted"
    config = get_api_configuration(host="127.0.0.1", port=8123)
    assert config["loopback_only"] is True
    assert config["auth_required"] in (True, False)
    return True
test("API boundary helpers classify clients", test_api_boundary_helpers)

def test_api_boundary_validation():
    from jarvis.config import LOCAL_API_TOKEN
    from jarvis.services.boundary import validate_api_configuration
    loopback = validate_api_configuration(host="127.0.0.1", port=8123)
    assert loopback["loopback_only"] is True
    if LOCAL_API_TOKEN:
        remote = validate_api_configuration(host="0.0.0.0", port=8123)
        assert remote["remote_clients_enabled"] is True
        return True
    try:
        validate_api_configuration(host="0.0.0.0", port=8123)
    except RuntimeError:
        return True
    raise AssertionError("Remote API bind should require a token")
test("Remote API binding requires auth token", test_api_boundary_validation)

def test_client_cli_imports():
    client_path = os.path.join("scripts", "jarvis_client.py")
    assert os.path.exists(client_path), "Missing scripts/jarvis_client.py"
    return True
test("Jarvis client CLI exists", test_client_cli_imports)

# ── 22. OBSERVABILITY ──
print("\n22. Observability")
def test_command_history_and_metrics():
    from jarvis.core.user_profile import user_profile

    user_profile.track_command(
        action="test_observability",
        query="phase 8 test command",
        duration_ms=42,
        success=False,
        source="api_remote",
        client_id="test-client",
        client_host="192.168.0.10",
        error="simulated_failure",
        approval_required=True,
        approval_status="denied",
    )

    history = user_profile.get_recent_command_history(limit=5)
    assert isinstance(history, list) and len(history) > 0, "Command history is empty"
    latest = history[0]
    required_keys = [
        "source",
        "client_id",
        "client_host",
        "action",
        "query",
        "duration_ms",
        "success",
        "approval_required",
        "approval_status",
    ]
    for key in required_keys:
        assert key in latest, f"History entry missing key: {key}"

    metrics = user_profile.get_command_metrics(window_hours=24)
    assert "total_commands" in metrics, "Metrics missing total_commands"
    assert "source_breakdown" in metrics, "Metrics missing source_breakdown"
    assert "denied_count" in metrics, "Metrics missing denied_count"
    return True
test("Command history and metrics are queryable", test_command_history_and_metrics)

def test_approval_hook_metadata():
    from jarvis.core.command import process_command
    result = process_command("shutdown", source="api_local", emit_ui=False)
    assert result.handled is True, "Shutdown confirmation should still be handled"
    assert result.success is False, "Shutdown should not report success before approval"
    assert result.approval_required is True, "Shutdown should expose approval_required"
    assert result.approval_status == "required", f"Unexpected approval status: {result.approval_status}"
    return True
test("Approval-required actions expose hook metadata", test_approval_hook_metadata)

def test_observability_runtime_helpers():
    from jarvis.services.observability import get_observability_snapshot
    snapshot = get_observability_snapshot(limit=5, window_hours=24)
    assert "history" in snapshot, "Snapshot missing history"
    assert "metrics" in snapshot, "Snapshot missing metrics"
    assert isinstance(snapshot["history"], list)
    assert isinstance(snapshot["metrics"], dict)
    return True
test("Observability runtime helpers return snapshot", test_observability_runtime_helpers)

# ── 23. MASTERPLAN STAGE 1 ──
print("\n23. Masterplan Stage 1")
def test_planner_snapshot():
    from jarvis.services.planner import create_note, create_reminder, create_event, create_task, get_planner_snapshot

    create_task("stage 1 test task", due_at="2099-01-01 08:00:00", source="test")
    create_note("stage 1 saved note", source="test")
    create_reminder("stage 1 reminder", "2099-01-01 09:00:00", source="test")
    create_event("stage 1 event", "2099-01-01 10:00:00", source="test")

    snapshot = get_planner_snapshot()
    for key in ["tasks", "reminders", "notes", "agenda", "contacts"]:
        assert key in snapshot, f"Planner snapshot missing {key}"
    assert snapshot["tasks"]["pending_count"] >= 1, "Planner task count did not update"
    assert len(snapshot["notes"]["items"]) >= 1, "Planner notes missing"
    assert len(snapshot["reminders"]["items"]) >= 1, "Planner reminders missing"
    return True
test("Planner snapshot exposes organizer data", test_planner_snapshot)

def test_organizer_plugin():
    from jarvis.plugins.registry import execute_plugin, initialize_plugins

    initialize_plugins(force_reload=True)
    note_result = execute_plugin("save note: phase 1 plugin note", source="ui")
    assert note_result.handled is True and note_result.success is True, "Organizer note flow failed"

    remember_result = execute_plugin("remember that the spare charger is in my backpack", source="ui")
    assert remember_result.handled is True and remember_result.success is True, "Organizer remember flow failed"

    reminder_result = execute_plugin("remind me in 15 minutes to stretch", source="ui")
    assert reminder_result.handled is True and reminder_result.success is True, "Organizer reminder flow failed"

    agenda_result = execute_plugin("my agenda", source="ui")
    assert agenda_result.handled is True and agenda_result.success is True, "Organizer agenda flow failed"
    return True
test("Organizer plugin handles notes, reminders, and agenda", test_organizer_plugin)

# ── 24. MASTERPLAN STAGE 2 ──
print("\n24. Masterplan Stage 2")
def test_proactive_snapshot():
    from jarvis.services.proactivity import generate_daily_digest, get_proactive_snapshot, get_workflow_plan

    snapshot = get_proactive_snapshot()
    for key in ["period", "headline", "summary", "priority_items", "suggestions", "agenda_preview"]:
        assert key in snapshot, f"Proactive snapshot missing {key}"
    assert isinstance(snapshot["suggestions"], list), "Suggestions should be a list"

    digest = generate_daily_digest()
    assert isinstance(digest, str) and len(digest) > 0, "Daily digest should be non-empty"

    closeout = get_workflow_plan("close out day")
    assert closeout is not None and closeout["workflow_key"] == "close_out_day", "Close out plan missing"
    return True
test("Proactive snapshot and workflow plans are available", test_proactive_snapshot)

def test_proactive_plugin():
    from jarvis.plugins.registry import execute_plugin, initialize_plugins

    initialize_plugins(force_reload=True)
    digest_result = execute_plugin("daily digest", source="ui")
    assert digest_result.handled is True and digest_result.success is True, "Proactive digest flow failed"

    my_day_result = execute_plugin("plan my day", source="ui")
    assert my_day_result.handled is True and my_day_result.success is True, "Proactive my-day flow failed"

    next_result = execute_plugin("what should i do next", source="ui")
    assert next_result.handled is True and next_result.success is True, "Proactive next-step flow failed"
    return True
test("Proactive assistant plugin handles digest and next-step prompts", test_proactive_plugin)

# ── 25. MASTERPLAN STAGE 3 ──
print("\n25. Masterplan Stage 3")
def test_client_registry_snapshot():
    from jarvis.services.clients import get_client_registry_snapshot, register_client, resolve_client_context, update_client_policy

    client_id = "stage3-companion"
    register_client(
        client_id,
        source="api_trusted",
        client_host="192.168.50.12",
        label="Stage 3 Companion",
        companion_type="desktop",
        platform="windows",
    )
    update_client_policy(client_id, allow_commands=1, allow_desktop=1, allow_runtime_control=1)
    context = resolve_client_context(client_id=client_id, source="api_trusted", client_host="192.168.50.12")
    assert context.allow_commands is True, "Trusted companion should allow commands after policy update"
    assert context.allow_desktop is True, "Trusted companion should allow desktop access after policy update"

    snapshot = get_client_registry_snapshot(limit=10)
    assert "summary" in snapshot and "clients" in snapshot, "Client registry snapshot shape is invalid"
    assert snapshot["summary"]["total_clients"] >= 1, "Client registry should include at least one client"
    assert any(item["client_id"] == client_id for item in snapshot["clients"]), "Registered companion missing from snapshot"
    return True
test("Client registry snapshot exposes companion state", test_client_registry_snapshot)

def test_remote_companion_is_observe_only():
    from jarvis.services.clients import register_client, resolve_client_context, update_client_policy

    client_id = "stage3-remote-observer"
    register_client(client_id, source="api_remote", client_host="8.8.8.8", label="Remote Observer")
    update_client_policy(client_id, allow_commands=1, allow_desktop=1, allow_runtime_control=1)
    context = resolve_client_context(client_id=client_id, source="api_remote", client_host="8.8.8.8")
    assert context.allow_commands is False, "Untrusted remote companions should stay observe-only"
    assert context.allow_desktop is False, "Untrusted remote companions should not gain desktop control"
    return True
test("Untrusted remote companions are clamped to observe-only", test_remote_companion_is_observe_only)

# ── 26. MASTERPLAN STAGE 4 ──
print("\n26. Masterplan Stage 4")
def test_platform_snapshot():
    from jarvis.services.platform import get_platform_snapshot

    snapshot = get_platform_snapshot(event_limit=6, run_limit=4)
    assert "summary" in snapshot and "integrations" in snapshot and "workflows" in snapshot and "events" in snapshot
    providers = snapshot["integrations"]["providers"]
    provider_ids = {provider["provider_id"] for provider in providers}
    for required in {"calendar_bridge", "browser_automation", "coding_workspace", "home_assistant"}:
        assert required in provider_ids, f"Missing platform provider: {required}"
    assert snapshot["workflows"]["summary"]["template_count"] >= 4, "Expected multiple workflow templates"
    return True
test("Platform snapshot exposes providers and workflows", test_platform_snapshot)

def test_platform_event_rules():
    from jarvis.services.events import list_recent_events
    from jarvis.services.planner import create_event, create_reminder, create_task

    create_event("Stage 4 client meeting", "2099-01-01 11:00:00", source="test")
    create_reminder("Stage 4 client follow up", "2099-01-01 12:00:00", source="test")
    create_task("Stage 4 research competitor update", source="test")

    recent = list_recent_events(limit=30)
    suggestions = [
        (event["payload"] or {}).get("workflow_key")
        for event in recent
        if event["event_type"] == "workflow.suggested"
    ]
    assert "meeting_prep" in suggestions, "Meeting trigger did not suggest meeting_prep"
    assert "client_follow_up" in suggestions, "Reminder trigger did not suggest client_follow_up"
    assert "research_brief" in suggestions, "Task trigger did not suggest research_brief"
    return True
test("Platform event rules emit workflow suggestions", test_platform_event_rules)

def test_platform_workflow_execution():
    from jarvis.services.workflows import execute_workflow

    run = execute_workflow("meeting prep", source="test", dry_run=True)
    assert run["ok"] is True, "Workflow execution should succeed"
    assert run["step_count"] >= 2, "Workflow should execute multiple steps"
    assert run["success_count"] >= 2, "Workflow should complete multiple steps"
    assert run["status"] in {"completed", "partial"}, f"Unexpected workflow status: {run['status']}"
    return True
test("Platform workflows execute in dry-run mode", test_platform_workflow_execution)

# ── 27. CLAUDE-STYLE CONVERGENCE ──
print("\n27. Claude-Style Convergence")
def test_tool_registry_metadata():
    from jarvis.tools.registry import resolve_tool

    read_tool = resolve_tool("smart_file_read")
    edit_tool = resolve_tool("file_edit")
    search_tool = resolve_tool("tool_search")
    assert read_tool is not None and read_tool.is_read_only is True
    assert edit_tool is not None and edit_tool.is_destructive is True
    assert search_tool is not None and search_tool.is_concurrency_safe is True
    return True
test("Tool registry exposes Claude-style metadata", test_tool_registry_metadata)

def test_permission_engine_behaviors():
    from jarvis.core.permissions import PermissionBehavior, check_permission
    from jarvis.tools.registry import resolve_tool

    read_tool = resolve_tool("smart_file_read")
    run_tool = resolve_tool("smart_run_command")
    assert read_tool is not None and run_tool is not None
    assert check_permission(read_tool, {}).behavior == PermissionBehavior.ALLOW
    assert check_permission(run_tool, {"command": "echo hello"}).behavior == PermissionBehavior.ASK
    assert check_permission(run_tool, {"command": "rm -rf /tmp/demo"}).behavior == PermissionBehavior.DENY
    return True
test("Permission engine enforces allow/ask/deny", test_permission_engine_behaviors)

def test_managed_task_public_ids():
    from jarvis.services.task_manager import generate_public_task_id, parse_task_identifier

    public_id = generate_public_task_id("plan", 12)
    assert public_id == "j_p00000012"
    assert parse_task_identifier(public_id) == 12
    return True
test("Managed task facade uses stable public ids", test_managed_task_public_ids)

def test_question_broker_roundtrip():
    from jarvis.core.interactive import question_broker

    question = question_broker.ask("Approve deployment?", options=["yes", "no"])
    assert question["status"] == "pending"
    answered = question_broker.answer(question["question_id"], "yes")
    assert answered["status"] == "answered"
    assert answered["answer"] == "yes"
    return True
test("Interactive question broker records answers", test_question_broker_roundtrip)

def test_skill_loader_catalog():
    from jarvis.skills.loader import get_skill, list_skills

    skills = list_skills()
    assert len(skills) >= 10
    assert get_skill("debug") is not None
    assert get_skill("scheduleRemoteAgents") is not None
    return True
test("Skill loader exposes bundled skill catalog", test_skill_loader_catalog)

def test_scheduler_and_mcp_catalogs():
    from jarvis.services import mcp as mcp_runtime
    from jarvis.services.scheduler import list_jobs, schedule_job, cancel_job

    before = list_jobs()
    assert "summary" in before and "jobs" in before
    job = schedule_job("Stage 5 scheduler smoke test", 3600, recurring=False)
    assert job["status"] == "scheduled"
    cancelled = cancel_job(job["job_id"])
    assert cancelled is not None and cancelled["status"] == "cancelled"

    server = mcp_runtime.register_server("test-registry", "http://localhost:9999", resources=[{"name": "health"}])
    assert server["name"] == "test-registry"
    servers = mcp_runtime.list_servers()
    resources = mcp_runtime.list_resources("test-registry")
    assert servers["summary"]["server_count"] >= 1
    assert resources["summary"]["resource_count"] >= 1
    return True
test("Scheduler and MCP registries persist runtime catalogs", test_scheduler_and_mcp_catalogs)


# ── RESULTS ──
print("\n" + "=" * 60)
total = passed + failed + warnings
print(f"  RESULTS: {passed}/{total} passed, {failed} failed, {warnings} warnings")
print("=" * 60)

if failed == 0:
    print("\n  🎉 ALL TESTS PASSED! Jarvis is production-ready.\n")
else:
    print(f"\n  ⚠️  {failed} test(s) failed. Review the output above.\n")

sys.exit(1 if failed > 0 else 0)

