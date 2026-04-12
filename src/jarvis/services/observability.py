"""
Observability surfaces for command history and lightweight metrics.
"""

from __future__ import annotations

from jarvis.core.user_profile import user_profile


def get_command_history(limit: int = 12):
    return user_profile.get_recent_command_history(limit=limit)


def get_observability_metrics(window_hours: int = 24):
    return user_profile.get_command_metrics(window_hours=window_hours)


def get_observability_snapshot(limit: int = 12, window_hours: int = 24):
    return {
        "metrics": get_observability_metrics(window_hours=window_hours),
        "history": get_command_history(limit=limit),
    }
