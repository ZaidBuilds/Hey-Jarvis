"""
Response formatting agent.
"""

from __future__ import annotations


def format_response(execution: dict, intent: dict | None = None, task_plan: dict | None = None) -> str:
    execution = dict(execution or {})
    intent = dict(intent or {})
    task_plan = dict(task_plan or {})

    if execution.get("success") and execution.get("handled"):
        action = execution.get("action") or intent.get("action") or "request"
        plan_type = task_plan.get("plan_type") or "direct"
        return f"Completed via {plan_type}: {action}."

    if execution.get("approval_required"):
        return "Action is waiting for approval."

    if execution.get("error"):
        return f"Request failed: {execution['error']}"

    return "Request routed to conversation handling."


__all__ = ["format_response"]
