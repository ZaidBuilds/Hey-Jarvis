"""
High-level orchestration layer for Jarvis v2.
"""

from __future__ import annotations

from jarvis.agents.execution_agent import execute_request
from jarvis.agents.intent_agent import classify_request
from jarvis.agents.response_agent import format_response
from jarvis.agents.task_agent import build_task_plan


def orchestrate(user_input: str, source="orchestrator", emit_ui=True):
    """Classify, plan, execute, and format a response for a user request."""
    intent = classify_request(user_input)
    task_plan = build_task_plan(user_input, intent=intent)
    execution = execute_request(
        user_input,
        source=source,
        emit_ui=emit_ui,
        intent=intent,
        task_plan=task_plan,
    )
    return {
        "intent": intent,
        "task_plan": task_plan,
        "execution": execution,
        "response": format_response(execution, intent=intent, task_plan=task_plan),
    }


__all__ = ["orchestrate"]
