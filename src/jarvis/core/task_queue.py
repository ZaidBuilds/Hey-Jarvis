"""
Stable task queue facade over the operator runtime.
"""

from __future__ import annotations

from jarvis.brain.runtime import (
    cancel_task,
    get_operator_runtime_snapshot,
    get_task_snapshot,
    list_recent_tasks,
    submit_task,
    wait_for_task,
)


def enqueue_command(command: str, source="queue", wait=False, timeout=30, payload=None):
    """Submit a command into the persisted task queue."""
    return submit_task(
        goal=command,
        source=source,
        payload=payload or {},
        wait=wait,
        timeout=timeout,
        compatibility_mode=True,
    )


def enqueue_task(goal: str, source="queue", payload=None, wait=False, timeout=30):
    """Submit a general multi-step task into the operator queue."""
    return submit_task(
        goal=goal,
        source=source,
        payload=payload or {},
        wait=wait,
        timeout=timeout,
        compatibility_mode=False,
    )


def get_queue_status(limit=10, status=None):
    """Return recent task and approval state for dashboards and APIs."""
    tasks = list_recent_tasks(limit=limit, status=status)
    runtime = get_operator_runtime_snapshot(limit_tasks=limit, limit_approvals=limit)
    return {
        "summary": tasks["summary"],
        "tasks": tasks["tasks"],
        "approvals": runtime["approvals"],
    }


__all__ = [
    "cancel_task",
    "enqueue_command",
    "enqueue_task",
    "get_queue_status",
    "get_task_snapshot",
    "wait_for_task",
]
