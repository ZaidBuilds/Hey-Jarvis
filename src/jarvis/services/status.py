"""
Runtime status helpers for the dashboard and local API.
"""

from __future__ import annotations

import os

from jarvis.ai.ollama_runtime import get_available_ollama_models, get_configured_ollama_model, resolve_ollama_model
from jarvis.services.boundary import get_api_configuration
from jarvis.config import AI_MODEL, ALLOW_NETWORK, SERVICE_MODE, VOICE_MODE
from jarvis.core.interactive import question_broker
from jarvis.core.tool_catalog import get_tool_catalog
from jarvis.brain.runtime import get_operator_runtime_status
from jarvis.services import mcp as mcp_runtime
from jarvis.services.clients import get_client_registry_snapshot
from jarvis.services.platform import get_platform_snapshot
from jarvis.services.scheduler import list_jobs
from jarvis.brain import get_realtime_snapshot
from jarvis.skills.loader import list_skills
from jarvis.audio.tts import get_tts_capabilities


def get_runtime_status():
    configured_model = get_configured_ollama_model()
    detected_source, detected_models = get_available_ollama_models()
    resolved_model, model_source, detected_models = resolve_ollama_model(configured_model)
    tool_catalog = get_tool_catalog()
    plugins = tool_catalog["plugins"]
    api_config = get_api_configuration()
    client_snapshot = get_client_registry_snapshot(limit=6)
    client_summary = client_snapshot["summary"]
    platform_snapshot = get_platform_snapshot(event_limit=6, run_limit=4)
    platform_summary = platform_snapshot["summary"]
    operator_status = get_operator_runtime_status()
    realtime_snapshot = get_realtime_snapshot(limit_events=6, limit_turns=6)
    realtime_summary = realtime_snapshot["summary"]
    active_session = realtime_snapshot.get("active_session") or {}
    skills = list_skills()
    scheduler_snapshot = list_jobs()
    mcp_servers = mcp_runtime.list_servers()
    mcp_resources = mcp_runtime.list_resources()
    pending_questions = question_broker.list_pending()
    tts_capabilities = get_tts_capabilities()

    return {
        "assistant_name": "jarvis",
        "runtime_mode": "service" if SERVICE_MODE else "dashboard",
        "voice_mode": VOICE_MODE,
        "ai_backend": AI_MODEL,
        "configured_ollama_model": configured_model,
        "resolved_ollama_model": resolved_model,
        "model_resolution_source": model_source,
        "detected_model_source": detected_source,
        "detected_ollama_models": detected_models,
        "allow_network": ALLOW_NETWORK,
        "local_api_host": api_config["host"],
        "local_api_port": api_config["port"],
        "local_api_base_url": api_config["base_url"],
        "local_api_loopback_only": api_config["loopback_only"],
        "local_api_remote_clients_enabled": api_config["remote_clients_enabled"],
        "local_api_auth_required": api_config["auth_required"],
        "local_api_secured": api_config["token_configured"],
        "trusted_networks": api_config["trusted_networks"],
        "trusted_networks_enabled": api_config["trusted_networks_enabled"],
        "client_count": client_summary["total_clients"],
        "trusted_client_count": client_summary["trusted_clients"],
        "active_client_count": client_summary["active_clients"],
        "control_client_count": client_summary["control_clients"],
        "integration_count": platform_summary["integration_count"],
        "available_integration_count": platform_summary["available_integration_count"],
        "workflow_template_count": platform_summary["workflow_template_count"],
        "recent_workflow_run_count": platform_summary["recent_workflow_run_count"],
        "recent_event_count": platform_summary["recent_event_count"],
        "operator_agent_count": operator_status["agent_count"],
        "operator_enabled_agent_count": operator_status["enabled_agent_count"],
        "operator_recent_task_count": operator_status["recent_task_count"],
        "operator_pending_approval_count": operator_status["pending_approval_count"],
        "operator_browser_available": operator_status["browser_available"],
        "operator_terminal_available": operator_status["terminal_available"],
        "operator_filesystem_available": operator_status["filesystem_available"],
        "operator_screenshot_available": operator_status["screenshot_available"],
        "session_count": realtime_summary["session_count"],
        "session_state": realtime_summary["active_state"],
        "active_session_id": realtime_summary["active_session_id"],
        "active_turn_id": realtime_summary["active_turn_id"],
        "active_task_id": active_session.get("active_task_id"),
        "conversation_mode": active_session.get("mode") or "default",
        "active_plan_task_id": active_session.get("active_plan_task_id"),
        "pending_question_id": active_session.get("pending_question_id"),
        "last_intent": active_session.get("last_intent"),
        "skill_count": len(skills),
        "scheduled_job_count": scheduler_snapshot["summary"]["total_jobs"],
        "active_scheduled_job_count": scheduler_snapshot["summary"]["active_jobs"],
        "mcp_server_count": mcp_servers["summary"]["server_count"],
        "mcp_resource_count": mcp_resources["summary"]["resource_count"],
        "pending_question_count": len(pending_questions),
        "edge_tts_available": tts_capabilities["edge_tts_available"],
        "pyttsx3_available": tts_capabilities["pyttsx3_available"],
        "backend_tts_available": tts_capabilities["backend_tts_available"],
        "preferred_tts_backend": tts_capabilities["preferred_tts_backend"],
        "plugin_count": len(plugins),
        "builtin_tool_group_count": len(tool_catalog["builtin_groups"]),
        "tool_count": len(tool_catalog["builtin_groups"]) + len(plugins),
    }


def set_runtime_ollama_model(model_name: str):
    model_name = str(model_name or "").strip()
    _, detected = get_available_ollama_models()
    if not model_name:
        raise ValueError("missing_model")
    if detected and model_name not in detected:
        raise ValueError("unknown_model")

    os.environ["JARVIS_OLLAMA_MODEL"] = model_name
    return get_runtime_status()


