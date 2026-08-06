"""
Canonical public task facade over the operator runtime and store.
"""

from __future__ import annotations

import re
from typing import Any

from jarvis.core.plan_mode import enter_plan_mode, exit_plan_mode, generate_plan_draft
from jarvis.brain.runtime import (
    get_task_snapshot as _get_task_snapshot,
    list_recent_tasks as _list_recent_tasks,
    resolve_task_approval as _resolve_task_approval,
    submit_task as _submit_task,
)
from jarvis.brain.store import (
    get_task_runs,
    get_artifacts_for_tasks,
    create_approval_request,
    create_task_artifact,
    create_task_run,
    create_task_step,
    get_approval_request,
    get_task_snapshot,
    get_task_run,
    list_approval_requests,
    list_task_artifacts,
    resolve_approval_request,
    update_task_run,
    update_task_step,
)
from jarvis.brain import list_sessions, resume_session, update_session_metadata


TASK_TYPE_PREFIXES = {
    "bash": "b",
    "agent": "a",
    "workflow": "w",
    "monitor": "m",
    "plan": "p",
    "skill": "s",
    "repl": "r",
    "schedule": "c",
    "remote_trigger": "t",
    "mcp": "x",
}

STATUS_MAP = {
    "queued": "pending",
    "planning": "running",
    "running": "running",
    "awaiting_approval": "awaiting_approval",
    "awaiting_input": "awaiting_input",
    "completed": "completed",
    "failed": "failed",
    "cancelled": "killed",
    "killed": "killed",
}


def generate_public_task_id(task_type: str, task_id: int) -> str:
    prefix = TASK_TYPE_PREFIXES.get(str(task_type or "agent").strip().lower(), "u")
    return f"j_{prefix}{int(task_id):08d}"


def parse_task_identifier(task_id: Any) -> int:
    if isinstance(task_id, int):
        return task_id
    clean = str(task_id or "").strip()
    if clean.isdigit():
        return int(clean)
    match = re.fullmatch(r"j_[a-z](\d+)", clean)
    if not match:
        raise ValueError("invalid_task_id")
    return int(match.group(1))


def _task_type(task: dict) -> str:
    payload = task.get("payload") or {}
    return str(payload.get("task_type") or payload.get("execution_mode") or "agent").strip().lower() or "agent"


def _normalize_status(status: str) -> str:
    return STATUS_MAP.get(str(status or "").strip().lower(), str(status or "unknown").strip().lower() or "unknown")


def _normalize_task(task: dict) -> dict:
    task_type = _task_type(task)
    result_payload = task.get("result_payload") or {}
    return {
        "task_id": generate_public_task_id(task_type, task["id"]),
        "internal_id": task["id"],
        "task_type": task_type,
        "status": _normalize_status(task.get("status")),
        "parent_task_id": generate_public_task_id(_task_type(get_task_run(task["parent_task_id"]) or {"payload": {"task_type": "agent"}}), task["parent_task_id"]) if task.get("parent_task_id") else None,
        "session_id": (task.get("payload") or {}).get("session_id") or result_payload.get("session_id"),
        "description": task.get("goal") or "",
        "summary": task.get("summary") or "",
        "approval_state": result_payload.get("approval_status") or ("required" if task.get("status") == "awaiting_approval" else "not_required"),
        "artifact_refs": [
            {"id": item.get("id"), "type": item.get("artifact_type"), "label": item.get("label"), "path": item.get("path")}
            for item in list_task_artifacts(task["id"], limit=8)
        ],
        "started_at": task.get("started_at"),
        "finished_at": task.get("finished_at"),
        "budget": (task.get("payload") or {}).get("budget") or {},
        "result_payload": result_payload,
    }


def _normalize_snapshot(snapshot: dict | None) -> dict | None:
    if snapshot is None:
        return None
    task = _normalize_task(snapshot["task"])
    steps = []
    for step in snapshot.get("steps") or []:
        item = dict(step)
        item["status"] = _normalize_status(step.get("status"))
        steps.append(item)
    approvals = [dict(item) for item in snapshot.get("approvals") or []]
    artifacts = [dict(item) for item in snapshot.get("artifacts") or []]
    return {"task": task, "steps": steps, "approvals": approvals, "artifacts": artifacts}


def create_task(
    goal: str,
    *,
    task_type: str = "agent",
    source: str = "unknown",
    payload: dict | None = None,
    session_id: str | None = None,
    client_id: str | None = None,
    client_host: str | None = None,
    wait: bool = False,
    client_context=None,
):
    payload = dict(payload or {})
    payload["task_type"] = str(task_type or "agent").strip().lower() or "agent"
    if session_id:
        payload["session_id"] = session_id

    if payload["task_type"] == "plan":
        return _normalize_snapshot(_submit_plan(goal, source=source, payload=payload, client_id=client_id, client_host=client_host))
    if payload["task_type"] == "skill":
        return _normalize_snapshot(_submit_skill(goal, source=source, payload=payload, client_id=client_id, client_host=client_host))
    if payload["task_type"] == "mcp":
        return _normalize_snapshot(_submit_mcp(goal, source=source, payload=payload, client_id=client_id, client_host=client_host))

    snapshot = _submit_task(
        goal=goal,
        source=source,
        payload=payload,
        client_context=client_context,
        client_id=client_id,
        client_host=client_host,
        wait=wait,
    )
    return _normalize_snapshot(snapshot)


def _submit_plan(goal: str, *, source: str, payload: dict, client_id=None, client_host=None):
    session_id = payload.get("session_id")
    task = create_task_run(goal=goal, source=source, client_id=client_id, client_host=client_host, payload=payload)
    update_task_run(task["id"], status="planning", mark_started=True)
    step = create_task_step(task["id"], step_type="plan", title="Generate execution plan", status="running", input_payload=payload)
    plan = generate_plan_draft(goal)
    update_task_step(step["id"], status="completed", output_payload=plan.as_dict(), mark_started=True, mark_finished=True)
    create_task_artifact(task["id"], "plan_document", "Plan Draft", step_id=step["id"], content_text="\n".join(plan.steps), payload=plan.as_dict())
    approval = create_approval_request(
        task["id"],
        step["id"],
        approval_type="plan_execution",
        action_name="execute_plan",
        reason=plan.summary,
        requested_payload={"goal": goal, "payload": payload, "approved_plan": plan.as_dict()},
    )
    update_task_run(task["id"], status="awaiting_approval", summary=plan.summary, result_payload={"plan": plan.as_dict(), "approval_status": "required", "pending_approval_id": approval["id"]})
    if session_id:
        enter_plan_mode(session_id)
        update_session_metadata(session_id, active_plan_task_id=generate_public_task_id("plan", task["id"]), last_plan_task_id=generate_public_task_id("plan", task["id"]))
    return get_task_snapshot(task["id"])


def _submit_skill(goal: str, *, source: str, payload: dict, client_id=None, client_host=None):
    from jarvis.ai.agentic_engine import ai_think

    task = create_task_run(goal=goal, source=source, client_id=client_id, client_host=client_host, payload=payload)
    update_task_run(task["id"], status="running", mark_started=True)
    step = create_task_step(task["id"], step_type="skill", title=f"Skill: {payload.get('skill_name') or 'unknown'}", status="running", input_payload=payload)
    result_text = ai_think(str(payload.get("skill_prompt") or goal), max_tokens=1200)
    output = {"ok": True, "message": result_text, "skill_name": payload.get("skill_name")}
    update_task_step(step["id"], status="completed", output_payload=output, mark_started=True, mark_finished=True)
    create_task_artifact(task["id"], "skill_result", "Skill Result", step_id=step["id"], content_text=result_text, payload=output)
    update_task_run(task["id"], status="completed", summary=f"Skill {payload.get('skill_name')} completed.", result_payload=output, mark_finished=True)
    return get_task_snapshot(task["id"])


def _submit_mcp(goal: str, *, source: str, payload: dict, client_id=None, client_host=None):
    from jarvis.services import mcp as mcp_runtime

    action = str(payload.get("mcp_action") or "list_resources").strip().lower()
    task = create_task_run(goal=goal, source=source, client_id=client_id, client_host=client_host, payload=payload)
    update_task_run(task["id"], status="running", mark_started=True)
    step = create_task_step(task["id"], step_type="mcp", title=f"MCP: {action}", status="running", input_payload=payload)
    if action == "auth":
        result = mcp_runtime.authenticate_server(payload.get("server_name"), payload.get("token"))
    elif action == "read_resource":
        result = mcp_runtime.read_resource(payload.get("server_name"), payload.get("resource_name"))
    elif action == "register_server":
        result = mcp_runtime.register_server(payload.get("server_name"), payload.get("url"), resources=payload.get("resources"))
    else:
        result = mcp_runtime.list_resources(server_name=payload.get("server_name"))
    output = {"ok": result is not None, "message": f"MCP action {action} completed.", "data": result}
    update_task_step(step["id"], status="completed" if result is not None else "failed", output_payload=output, mark_started=True, mark_finished=True)
    create_task_artifact(task["id"], "mcp_result", "MCP Result", step_id=step["id"], content_text=str(result), payload=output)
    update_task_run(task["id"], status="completed" if result is not None else "failed", summary=output["message"], result_payload=output, mark_finished=True)
    return get_task_snapshot(task["id"])


def get_task(task_id: Any):
    return _normalize_snapshot(_get_task_snapshot(parse_task_identifier(task_id)))


def list_tasks(limit: int = 10, status: str | None = None):
    payload = _list_recent_tasks(limit=limit, status=status)
    tasks = payload.get("tasks") or []

    parent_ids = {t["parent_task_id"] for t in tasks if t.get("parent_task_id")}
    task_ids = {t["id"] for t in tasks}

    parent_tasks = get_task_runs(list(parent_ids)) if parent_ids else []
    parent_map = {p["id"]: p for p in parent_tasks}

    all_artifacts = get_artifacts_for_tasks(list(task_ids)) if task_ids else []
    artifacts_map = {}
    for a in all_artifacts:
        artifacts_map.setdefault(a["task_run_id"], []).append(a)

    def normalize_fast(task):
        task_type = _task_type(task)
        result_payload = task.get("result_payload") or {}

        parent_task_id = None
        if task.get("parent_task_id"):
            parent = parent_map.get(task["parent_task_id"]) or {"payload": {"task_type": "agent"}}
            parent_task_id = generate_public_task_id(_task_type(parent), task["parent_task_id"])

        task_artifacts = artifacts_map.get(task["id"]) or []
        artifact_refs = [
            {"id": item.get("id"), "type": item.get("artifact_type"), "label": item.get("label"), "path": item.get("path")}
            for item in task_artifacts[:8]
        ]

        return {
            "task_id": generate_public_task_id(task_type, task["id"]),
            "internal_id": task["id"],
            "task_type": task_type,
            "status": _normalize_status(task.get("status")),
            "parent_task_id": parent_task_id,
            "session_id": (task.get("payload") or {}).get("session_id") or result_payload.get("session_id"),
            "description": task.get("goal") or "",
            "summary": task.get("summary") or "",
            "approval_state": result_payload.get("approval_status") or ("required" if task.get("status") == "awaiting_approval" else "not_required"),
            "artifact_refs": artifact_refs,
            "started_at": task.get("started_at"),
            "finished_at": task.get("finished_at"),
            "budget": (task.get("payload") or {}).get("budget") or {},
            "result_payload": result_payload,
        }

    return {
        "summary": payload["summary"],
        "tasks": [normalize_fast(task) for task in tasks],
    }


def stop_task(task_id: Any):
    from jarvis.brain.runtime import cancel_task

    snapshot = cancel_task(parse_task_identifier(task_id))
    return _normalize_snapshot(snapshot)


def update_task(task_id: Any, *, summary: str | None = None, description: str | None = None, status: str | None = None):
    internal_id = parse_task_identifier(task_id)
    task = get_task_run(internal_id)
    if task is None:
        return None
    payload = dict(task.get("payload") or {})
    if description is not None:
        task["goal"] = str(description)
        payload["description_override"] = str(description)
    snapshot = update_task_run(internal_id, summary=summary or task.get("summary"), status=status or task.get("status"), payload=payload)
    return _normalize_snapshot(get_task_snapshot(snapshot["id"]))


def get_task_output(task_id: Any) -> dict:
    internal_id = parse_task_identifier(task_id)
    snapshot = get_task_snapshot(internal_id)
    if snapshot is None:
        raise ValueError("unknown_task")
    outputs = []
    for step in snapshot.get("steps") or []:
        if step.get("output_payload"):
            outputs.append({"step_id": step["id"], "title": step["title"], "output": step["output_payload"]})
    return {
        "task": _normalize_task(snapshot["task"]),
        "outputs": outputs,
        "artifacts": [dict(item) for item in snapshot.get("artifacts") or []],
    }


def list_approvals(limit: int = 20, status: str | None = None, task_id: Any | None = None) -> dict:
    internal_id = parse_task_identifier(task_id) if task_id is not None else None
    approvals_data = list_approval_requests(task_id=internal_id, status=status, limit=limit)

    task_run_ids = {a["task_run_id"] for a in approvals_data}
    tasks = get_task_runs(list(task_run_ids)) if task_run_ids else []
    task_map = {t["id"]: t for t in tasks}

    approvals = []
    for item in approvals_data:
        approval = dict(item)
        task = task_map.get(approval["task_run_id"]) or {"id": approval["task_run_id"], "payload": {"task_type": "agent"}}
        approval["task_id"] = generate_public_task_id(_task_type(task), approval["task_run_id"])
        approval["step_id"] = approval.get("step_id")
        approvals.append(approval)

    return {
        "summary": {
            "total": len(approvals),
            "pending": len([item for item in approvals if item.get("status") == "pending"]),
        },
        "approvals": approvals,
    }


def resolve_approval(approval_id: int, decision: str, decided_by: str = "local_operator", note: str | None = None):
    approval = get_approval_request(int(approval_id))
    if approval is None:
        raise ValueError("unknown_approval")
    if approval["approval_type"] != "plan_execution":
        return _normalize_snapshot(_resolve_task_approval(int(approval_id), decision=decision, decided_by=decided_by, note=note))

    resolved = resolve_approval_request(int(approval_id), decision=decision, decided_by=decided_by, decision_note=note)
    task_id = resolved["task_run_id"]
    step_id = resolved["step_id"]
    requested = resolved.get("requested_payload") or {}
    payload = dict(requested.get("payload") or {})
    session_id = payload.get("session_id")
    if resolved["status"] == "rejected":
        update_task_step(step_id, status="cancelled", error="plan_rejected", mark_finished=True)
        update_task_run(task_id, status="cancelled", summary="Plan rejected.", error="plan_rejected", mark_finished=True)
        if session_id:
            update_session_metadata(session_id, active_plan_task_id=None)
        return _normalize_snapshot(get_task_snapshot(task_id))

    child = _submit_task(
        goal=requested.get("goal") or "",
        source="plan_execution",
        payload={**payload, "approved_plan": requested.get("approved_plan"), "parent_plan_task_id": task_id},
        wait=False,
    )
    update_task_step(step_id, status="completed", output_payload={"execution_task_id": child["task"]["id"]}, mark_finished=True)
    update_task_run(
        task_id,
        status="completed",
        summary="Plan approved. Implementation task created.",
        result_payload={
            "plan": requested.get("approved_plan"),
            "approval_status": "approved",
            "execution_task_id": generate_public_task_id(_task_type(child["task"]), child["task"]["id"]),
        },
        mark_finished=True,
    )
    if session_id:
        exit_plan_mode(session_id)
        update_session_metadata(session_id, active_plan_task_id=None)
    return _normalize_snapshot(get_task_snapshot(task_id))


def get_session_catalog(limit: int = 12) -> dict:
    sessions = list_sessions(limit=limit)
    return {
        "summary": {"total_sessions": len(sessions)},
        "sessions": sessions,
    }


def resume_conversation_session(session_id: str):
    return resume_session(session_id)

