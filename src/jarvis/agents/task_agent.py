"""
Task planning agent.
"""

from __future__ import annotations

from jarvis.brain.manifests import match_specialists
from jarvis.services.workflows import get_workflow_template


def build_task_plan(user_input: str, intent: dict | None = None) -> dict:
    text = str(user_input or "").strip()
    intent = dict(intent or {})
    workflow = get_workflow_template(text)
    specialists = match_specialists(text)

    if workflow:
        return {
            "plan_type": "workflow",
            "workflow": workflow,
            "specialists": specialists,
            "steps": workflow.get("steps", []),
        }

    action = intent.get("action") or "chat"
    if action != "chat":
        return {
            "plan_type": "direct_action",
            "action": action,
            "params": intent.get("params", {}),
            "specialists": specialists,
            "steps": [{"label": f"Execute {action}", "type": "action"}],
        }

    return {
        "plan_type": "conversation",
        "specialists": specialists,
        "steps": [{"label": "Route to response model", "type": "llm"}],
    }


__all__ = ["build_task_plan"]

