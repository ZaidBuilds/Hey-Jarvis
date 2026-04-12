"""
Unified platform snapshot for integrations, workflows, and recent events.
"""

from __future__ import annotations

from jarvis.services.events import get_event_snapshot
from jarvis.services.integrations import get_integration_catalog
from jarvis.services.workflows import execute_workflow, get_workflow_snapshot


def get_platform_snapshot(event_limit: int = 8, run_limit: int = 6, event_window_hours: int = 24):
    integrations = get_integration_catalog()
    workflows = get_workflow_snapshot(limit_runs=run_limit)
    events = get_event_snapshot(limit=event_limit, window_hours=event_window_hours)
    return {
        "summary": {
            "integration_count": integrations["summary"]["total_providers"],
            "available_integration_count": integrations["summary"]["available_providers"],
            "workflow_template_count": workflows["summary"]["template_count"],
            "recent_workflow_run_count": workflows["summary"]["recent_run_count"],
            "recent_event_count": events["summary"]["recent_event_count"],
        },
        "integrations": integrations,
        "workflows": workflows,
        "events": events,
    }


def run_platform_workflow(workflow_name: str, params: dict | None = None, source: str = "unknown", dry_run: bool = True):
    return execute_workflow(workflow_name, params=params, source=source, dry_run=dry_run)

