"""
Outreach-oriented workflow facade.
"""

from __future__ import annotations

from jarvis.services.workflows import execute_workflow, get_workflow_template


def run_outreach_flow(params: dict | None = None, dry_run=True):
    return execute_workflow("client follow up", params=params or {}, source="outreach_flow", dry_run=dry_run)


def describe_outreach_flow():
    return get_workflow_template("client follow up")


__all__ = ["describe_outreach_flow", "run_outreach_flow"]

