"""
Provider adapter registry for Jarvis platform workflows.
"""

from __future__ import annotations

import os
import subprocess
from dataclasses import asdict, dataclass

from jarvis.services.events import emit_event
from jarvis.services.planner import get_agenda, list_events, list_reminders


def _env_flag(name: str) -> str:
    return os.getenv(name, "").strip()


def _has_git_repo() -> bool:
    return os.path.isdir(".git")


def _safe_git_output(args):
    try:
        result = subprocess.run(
            ["git", *args],
            capture_output=True,
            text=True,
            timeout=5,
            check=False,
        )
        if result.returncode != 0:
            return ""
        return result.stdout.strip()
    except Exception:
        return ""


@dataclass(frozen=True)
class IntegrationAdapter:
    provider_id: str
    name: str
    category: str
    description: str
    capabilities: tuple[str, ...]
    actions: tuple[str, ...]
    available: bool = True
    configured: bool = False
    event_enabled: bool = True

    def as_dict(self) -> dict:
        payload = asdict(self)
        payload["capabilities"] = list(self.capabilities)
        payload["actions"] = list(self.actions)
        return payload


def _calendar_adapter() -> IntegrationAdapter:
    configured = bool(_env_flag("JARVIS_CALENDAR_PROVIDER"))
    description = "Planner-backed calendar bridge with optional external calendar provider hooks."
    return IntegrationAdapter(
        provider_id="calendar_bridge",
        name="Calendar Bridge",
        category="calendar",
        description=description,
        capabilities=("agenda.read", "events.read", "meeting.detect"),
        actions=("agenda_summary", "meeting_context"),
        available=True,
        configured=configured,
        event_enabled=True,
    )


def _browser_adapter() -> IntegrationAdapter:
    return IntegrationAdapter(
        provider_id="browser_automation",
        name="Browser Automation",
        category="browser",
        description="Search and research planning adapter for browser-oriented workflows.",
        capabilities=("research.plan", "search.prepare", "reference.bundle"),
        actions=("research_brief", "search_plan"),
        available=True,
        configured=True,
        event_enabled=False,
    )


def _coding_adapter() -> IntegrationAdapter:
    return IntegrationAdapter(
        provider_id="coding_workspace",
        name="Coding Workspace",
        category="coding",
        description="Repo-aware adapter for workspace status and technical workflow context.",
        capabilities=("repo.status", "workspace.summary", "project.context"),
        actions=("workspace_summary", "repo_status"),
        available=True,
        configured=_has_git_repo(),
        event_enabled=True,
    )


def _home_adapter() -> IntegrationAdapter:
    url = _env_flag("JARVIS_HOME_ASSISTANT_URL")
    token = _env_flag("JARVIS_HOME_ASSISTANT_TOKEN")
    return IntegrationAdapter(
        provider_id="home_assistant",
        name="Home Assistant",
        category="home",
        description="Home/device integration adapter with config-only readiness in this stage.",
        capabilities=("home.status", "scene.prepare", "entity.summary"),
        actions=("connection_status", "scene_plan"),
        available=bool(url),
        configured=bool(url and token),
        event_enabled=True,
    )


def _provider_map():
    providers = [_calendar_adapter(), _browser_adapter(), _coding_adapter(), _home_adapter()]
    return {provider.provider_id: provider for provider in providers}


def list_integration_adapters():
    return [provider.as_dict() for provider in _provider_map().values()]


def get_integration_catalog():
    providers = list_integration_adapters()
    return {
        "summary": {
            "total_providers": len(providers),
            "available_providers": sum(1 for provider in providers if provider["available"]),
            "configured_providers": sum(1 for provider in providers if provider["configured"]),
            "event_enabled_providers": sum(1 for provider in providers if provider["event_enabled"]),
        },
        "providers": providers,
    }


def _calendar_agenda_summary():
    agenda = get_agenda(limit=5)
    if not agenda:
        return {
            "message": "No upcoming calendar or reminder items are scheduled.",
            "data": {"items": []},
        }
    lines = [f"{item['label']} at {item['when_label']}" for item in agenda[:3]]
    return {
        "message": f"Upcoming agenda: {'; '.join(lines)}.",
        "data": {"items": agenda},
    }


def _calendar_meeting_context():
    events = list_events(limit=6, days=7)
    meetings = [
        event
        for event in events
        if any(token in str(event.get("title") or "").lower() for token in ("meeting", "call", "demo", "client"))
    ]
    if not meetings:
        return {
            "message": "No meeting-focused events are coming up right now.",
            "data": {"items": []},
        }
    meeting = meetings[0]
    return {
        "message": f"Next meeting context is {meeting['title']} at {meeting['starts_label']}.",
        "data": {"items": meetings, "focus_event": meeting},
    }


def _browser_research_brief(topic: str):
    clean_topic = str(topic or "").strip() or "current priorities"
    queries = [
        f"{clean_topic} overview",
        f"{clean_topic} latest updates",
        f"{clean_topic} comparison",
    ]
    return {
        "message": f"Research brief ready for {clean_topic}. Suggested searches: {', '.join(queries)}.",
        "data": {"topic": clean_topic, "queries": queries},
    }


def _browser_search_plan(topic: str):
    clean_topic = str(topic or "").strip() or "current priorities"
    return {
        "message": f"Browser plan prepared for {clean_topic}. Start with Google, then save findings into a note.",
        "data": {"topic": clean_topic, "targets": ["google", "youtube", "saved_note"]},
    }


def _coding_workspace_summary():
    branch = _safe_git_output(["branch", "--show-current"]) or "unknown"
    status = _safe_git_output(["status", "--short"])
    changed_files = [line for line in status.splitlines() if line.strip()]
    summary = (
        f"Workspace is on branch {branch} with {len(changed_files)} changed file"
        f"{'s' if len(changed_files) != 1 else ''}."
    )
    return {
        "message": summary,
        "data": {"branch": branch, "changed_files": changed_files[:20]},
    }


def _coding_repo_status():
    status = _safe_git_output(["status", "--short"])
    changed_files = [line for line in status.splitlines() if line.strip()]
    if not changed_files:
        return {
            "message": "Workspace is clean right now.",
            "data": {"changed_files": []},
        }
    return {
        "message": f"Repo status captured with {len(changed_files)} changed files.",
        "data": {"changed_files": changed_files[:20]},
    }


def _home_connection_status():
    url = _env_flag("JARVIS_HOME_ASSISTANT_URL")
    token = _env_flag("JARVIS_HOME_ASSISTANT_TOKEN")
    if not url:
        return {
            "message": "Home Assistant is not configured yet. Set JARVIS_HOME_ASSISTANT_URL to enable it.",
            "data": {"configured": False},
        }
    return {
        "message": "Home Assistant connection profile is configured." if token else "Home Assistant URL is set but token is missing.",
        "data": {"configured": bool(token), "url": url},
    }


def _home_scene_plan():
    return {
        "message": "Home scene plan ready. Recommended scenes: focus, meeting, relax.",
        "data": {"scenes": ["focus", "meeting", "relax"]},
    }


def run_integration_action(provider_id: str, action: str, params: dict | None = None, dry_run: bool = True):
    provider_id = str(provider_id or "").strip()
    action = str(action or "").strip()
    params = dict(params or {})
    providers = _provider_map()
    provider = providers.get(provider_id)
    if provider is None:
        raise ValueError("unknown_provider")
    if action not in provider.actions:
        raise ValueError("unknown_provider_action")

    if provider_id == "calendar_bridge":
        result = _calendar_agenda_summary() if action == "agenda_summary" else _calendar_meeting_context()
    elif provider_id == "browser_automation":
        topic = params.get("topic") or params.get("query") or params.get("label") or "current priorities"
        result = _browser_research_brief(topic) if action == "research_brief" else _browser_search_plan(topic)
    elif provider_id == "coding_workspace":
        result = _coding_workspace_summary() if action == "workspace_summary" else _coding_repo_status()
    else:
        result = _home_connection_status() if action == "connection_status" else _home_scene_plan()

    payload = {
        "provider": provider_id,
        "action": action,
        "dry_run": bool(dry_run),
        "configured": provider.configured,
        "available": provider.available,
        **(result.get("data") or {}),
    }
    emit_event("integration.action_executed", source=provider_id, payload=payload)
    return {
        "ok": True,
        "provider": provider_id,
        "action": action,
        "dry_run": bool(dry_run),
        "message": result["message"],
        "data": result.get("data") or {},
    }

