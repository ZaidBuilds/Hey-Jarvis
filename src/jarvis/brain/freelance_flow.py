"""
Freelance-oriented workflow facade.
"""

from __future__ import annotations

from jarvis.services.workflows import execute_workflow, get_workflow_template


def run_freelance_flow(params: dict | None = None, dry_run=True):
    return execute_workflow("research brief", params=params or {}, source="freelance_flow", dry_run=dry_run)


def describe_freelance_flow():
    return get_workflow_template("research brief")


__all__ = ["describe_freelance_flow", "run_freelance_flow"]

