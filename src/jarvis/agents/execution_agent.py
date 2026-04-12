"""
Execution agent for routing requests into the command/runtime layers.
"""

from __future__ import annotations

from jarvis.core.command import process_command


def execute_request(user_input: str, source="execution_agent", emit_ui=True, intent=None, task_plan=None):
    result = process_command(user_input, source=source, emit_ui=emit_ui)
    return {
        "handled": result.handled,
        "success": result.success,
        "action": result.action,
        "error": result.error,
        "approval_required": result.approval_required,
        "approval_status": result.approval_status,
        "intent": intent or {},
        "task_plan": task_plan or {},
        "result": result,
    }


__all__ = ["execute_request"]
