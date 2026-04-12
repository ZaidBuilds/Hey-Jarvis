"""
Unified runtime snapshot for dashboard and API consumers.
"""

from __future__ import annotations

from jarvis.core.interactive import question_broker
from jarvis.brain.runtime import get_operator_runtime_snapshot
from jarvis.services import mcp as mcp_runtime
from jarvis.services.clients import get_client_registry_snapshot
from jarvis.services.observability import get_observability_snapshot
from jarvis.services.platform import get_platform_snapshot
from jarvis.services.planner import get_planner_snapshot
from jarvis.services.proactivity import get_proactive_snapshot
from jarvis.services.scheduler import list_jobs
from jarvis.services.status import get_runtime_status
from jarvis.services.task_manager import get_session_catalog, list_approvals, list_tasks
from jarvis.brain import get_realtime_snapshot
from jarvis.skills.loader import list_skills


def get_runtime_snapshot():
    skills = list_skills()
    mcp_servers = mcp_runtime.list_servers()
    mcp_resources = mcp_runtime.list_resources()
    return {
        "runtime": get_runtime_status(),
        "realtime": get_realtime_snapshot(limit_events=10, limit_turns=8),
        "operator": get_operator_runtime_snapshot(limit_tasks=6, limit_approvals=6),
        "tasks": list_tasks(limit=6),
        "approvals": list_approvals(limit=6),
        "sessions": get_session_catalog(limit=8),
        "questions": {"summary": {"pending_count": len(question_broker.list_pending())}, "pending": question_broker.list_pending()},
        "skills": {"summary": {"skill_count": len(skills)}, "items": skills[:12]},
        "scheduler": list_jobs(),
        "mcp": {
            "summary": {
                "server_count": mcp_servers["summary"]["server_count"],
                "resource_count": mcp_resources["summary"]["resource_count"],
            },
            "servers": mcp_servers["servers"],
            "resources": mcp_resources["resources"],
        },
        "planner": get_planner_snapshot(task_limit=4, reminder_limit=4, note_limit=3, agenda_limit=5),
        "proactive": get_proactive_snapshot(),
        "clients": get_client_registry_snapshot(limit=6),
        "platform": get_platform_snapshot(event_limit=6, run_limit=4),
        "observability": get_observability_snapshot(limit=8, window_hours=24),
    }

