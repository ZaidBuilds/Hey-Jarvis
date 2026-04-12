"""
Platform workflow templates and execution engine.
"""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass

from jarvis.database.memory_db import get_connection
from jarvis.services.events import emit_event
from jarvis.services.integrations import run_integration_action
from jarvis.services.planner import get_planner_snapshot, list_events
from jarvis.services.proactivity import get_proactive_snapshot, get_workflow_plan


def _json_text(payload):
    return json.dumps(payload or {}, ensure_ascii=True)


def _json_payload(value):
    if not value:
        return {}
    try:
        payload = json.loads(value)
    except (TypeError, ValueError):
        return {}
    return payload if isinstance(payload, dict) else {}


@dataclass(frozen=True)
class WorkflowTemplate:
    workflow_key: str
    title: str
    description: str
    category: str
    risk_level: str = "low"
    aliases: tuple[str, ...] = ()
    steps: tuple[dict, ...] = ()

    def as_dict(self) -> dict:
        payload = asdict(self)
        payload["aliases"] = list(self.aliases)
        payload["steps"] = list(self.steps)
        return payload


WORKFLOW_TEMPLATES = (
    WorkflowTemplate(
        workflow_key="work_mode",
        title="Work Mode",
        description="Open the day with planner, coding, and advisory context.",
        category="productivity",
        risk_level="medium",
        aliases=("work mode", "start work mode", "work"),
        steps=(
            {"id": "planner", "label": "Planner snapshot", "type": "planner_summary"},
            {"id": "calendar", "label": "Agenda summary", "type": "integration", "provider": "calendar_bridge", "action": "agenda_summary"},
            {"id": "coding", "label": "Workspace summary", "type": "integration", "provider": "coding_workspace", "action": "workspace_summary"},
            {"id": "plan", "label": "Work plan", "type": "advisory_plan", "workflow_name": "work mode"},
        ),
    ),
    WorkflowTemplate(
        workflow_key="meeting_prep",
        title="Meeting Prep",
        description="Collect meeting context, planner state, and research prompts.",
        category="communication",
        risk_level="low",
        aliases=("prepare for meeting", "meeting prep", "client meeting"),
        steps=(
            {"id": "meeting", "label": "Meeting context", "type": "integration", "provider": "calendar_bridge", "action": "meeting_context"},
            {"id": "research", "label": "Research brief", "type": "integration", "provider": "browser_automation", "action": "research_brief", "params": {"topic": "{{meeting_title}}"}},
            {"id": "plan", "label": "Meeting plan", "type": "advisory_plan", "workflow_name": "prepare for meeting"},
        ),
    ),
    WorkflowTemplate(
        workflow_key="research_brief",
        title="Research Brief",
        description="Create a structured research starting point tied to the current repo or planner context.",
        category="research",
        risk_level="low",
        aliases=("research brief", "research workflow", "research topic"),
        steps=(
            {"id": "research", "label": "Research brief", "type": "integration", "provider": "browser_automation", "action": "research_brief", "params": {"topic": "{{topic}}"}},
            {"id": "search_plan", "label": "Search plan", "type": "integration", "provider": "browser_automation", "action": "search_plan", "params": {"topic": "{{topic}}"}},
            {"id": "workspace", "label": "Workspace summary", "type": "integration", "provider": "coding_workspace", "action": "workspace_summary"},
        ),
    ),
    WorkflowTemplate(
        workflow_key="client_follow_up",
        title="Client Follow Up",
        description="Surface reminders, meeting context, and follow-up suggestions for client work.",
        category="business",
        risk_level="low",
        aliases=("client follow up", "follow up workflow", "proposal follow up"),
        steps=(
            {"id": "meeting", "label": "Meeting context", "type": "integration", "provider": "calendar_bridge", "action": "meeting_context"},
            {"id": "planner", "label": "Planner snapshot", "type": "planner_summary"},
            {"id": "research", "label": "Follow-up plan", "type": "integration", "provider": "browser_automation", "action": "search_plan", "params": {"topic": "{{headline}}"}},
        ),
    ),
    WorkflowTemplate(
        workflow_key="close_out_day",
        title="Close Out Day",
        description="Review remaining tasks and shape tomorrow's agenda.",
        category="productivity",
        risk_level="low",
        aliases=("close out day", "shutdown routine", "end work", "wrap up"),
        steps=(
            {"id": "planner", "label": "Planner snapshot", "type": "planner_summary"},
            {"id": "calendar", "label": "Agenda summary", "type": "integration", "provider": "calendar_bridge", "action": "agenda_summary"},
            {"id": "plan", "label": "Close-out plan", "type": "advisory_plan", "workflow_name": "close out day"},
        ),
    ),
)


def _template_map():
    mapping = {}
    for template in WORKFLOW_TEMPLATES:
        mapping[template.workflow_key] = template
        for alias in template.aliases:
            mapping[str(alias).strip().lower()] = template
    return mapping


def list_workflow_templates():
    return [template.as_dict() for template in WORKFLOW_TEMPLATES]


def _resolve_template(workflow_name: str) -> WorkflowTemplate | None:
    name = str(workflow_name or "").strip().lower()
    if not name:
        return None
    return _template_map().get(name)


def get_workflow_template(workflow_name: str):
    template = _resolve_template(workflow_name)
    return template.as_dict() if template else None


def _load_context(params=None):
    params = dict(params or {})
    proactive = get_proactive_snapshot()
    meeting_events = [
        event
        for event in list_events(limit=6, days=7)
        if any(token in str(event.get("title") or "").lower() for token in ("meeting", "call", "demo", "client"))
    ]
    meeting = meeting_events[0] if meeting_events else {}
    topic = str(params.get("topic") or params.get("query") or proactive.get("headline") or "current priorities").strip()
    return {
        "topic": topic,
        "headline": proactive.get("headline") or "current priorities",
        "summary": proactive.get("summary") or "",
        "meeting_title": meeting.get("title") or topic,
        "meeting_time": meeting.get("starts_label") or "",
    }


def _render_value(value, context):
    if not isinstance(value, str):
        return value
    rendered = value
    for key, replacement in context.items():
        rendered = rendered.replace(f"{{{{{key}}}}}", str(replacement or ""))
    return rendered.strip()


def _render_params(params, context):
    return {
        key: _render_value(value, context)
        for key, value in (params or {}).items()
    }


def _persist_workflow_start(workflow_key: str, source: str, payload: dict):
    conn = get_connection()
    try:
        cursor = conn.execute(
            """
            INSERT INTO workflow_runs (workflow_key, source, status, started_at, payload)
            VALUES (?, ?, 'started', CURRENT_TIMESTAMP, ?)
            """,
            (workflow_key, str(source or "unknown").strip() or "unknown", _json_text(payload)),
        )
        run_id = int(cursor.lastrowid)
        conn.commit()
        return run_id
    finally:
        conn.close()


def _persist_workflow_finish(run_id: int, status: str, step_count: int, success_count: int, summary: str, payload: dict):
    conn = get_connection()
    try:
        conn.execute(
            """
            UPDATE workflow_runs
            SET status = ?, finished_at = CURRENT_TIMESTAMP, step_count = ?, success_count = ?, summary = ?, payload = ?
            WHERE id = ?
            """,
            (status, int(step_count), int(success_count), summary, _json_text(payload), int(run_id)),
        )
        conn.commit()
    finally:
        conn.close()


def _row_to_run(row):
    payload = _json_payload(row["payload"])
    return {
        "id": row["id"],
        "workflow_key": row["workflow_key"],
        "source": row["source"] or "unknown",
        "status": row["status"] or "unknown",
        "started_at": row["started_at"],
        "finished_at": row["finished_at"],
        "step_count": int(row["step_count"] or 0),
        "success_count": int(row["success_count"] or 0),
        "summary": row["summary"] or "",
        "payload": payload,
    }


def get_workflow_run_history(limit: int = 6):
    conn = get_connection()
    try:
        rows = conn.execute(
            """
            SELECT id, workflow_key, source, status, started_at, finished_at, step_count, success_count, summary, payload
            FROM workflow_runs
            ORDER BY id DESC
            LIMIT ?
            """,
            (max(1, min(int(limit or 6), 50)),),
        ).fetchall()
        return [_row_to_run(row) for row in rows]
    finally:
        conn.close()


def get_workflow_snapshot(limit_runs: int = 6):
    templates = list_workflow_templates()
    recent_runs = get_workflow_run_history(limit=limit_runs)
    return {
        "summary": {
            "template_count": len(templates),
            "recent_run_count": len(recent_runs),
        },
        "templates": templates,
        "recent_runs": recent_runs,
    }


def _execute_step(step: dict, context: dict, dry_run: bool):
    step_type = step.get("type")
    label = step.get("label") or step.get("id") or "step"

    if step_type == "integration":
        params = _render_params(step.get("params") or {}, context)
        result = run_integration_action(step["provider"], step["action"], params=params, dry_run=dry_run)
        return {
            "id": step.get("id"),
            "label": label,
            "type": step_type,
            "ok": bool(result.get("ok")),
            "message": result.get("message") or label,
            "data": result.get("data") or {},
        }

    if step_type == "advisory_plan":
        plan = get_workflow_plan(step.get("workflow_name"))
        if not plan:
            return {
                "id": step.get("id"),
                "label": label,
                "type": step_type,
                "ok": False,
                "message": f"No advisory plan is configured for {step.get('workflow_name')}.",
                "data": {},
            }
        return {
            "id": step.get("id"),
            "label": label,
            "type": step_type,
            "ok": True,
            "message": f"{plan['headline']} {plan['summary']}".strip(),
            "data": plan,
        }

    if step_type == "planner_summary":
        planner = get_planner_snapshot(task_limit=4, reminder_limit=4, note_limit=3, agenda_limit=4)
        summary = (
            f"Planner has {planner['tasks']['pending_count']} open tasks, "
            f"{planner['reminders']['pending_count']} reminders, and "
            f"{len(planner['agenda']['items'])} agenda items."
        )
        return {
            "id": step.get("id"),
            "label": label,
            "type": step_type,
            "ok": True,
            "message": summary,
            "data": planner,
        }

    return {
        "id": step.get("id"),
        "label": label,
        "type": step_type or "unknown",
        "ok": False,
        "message": f"Unsupported workflow step type: {step_type}",
        "data": {},
    }


def execute_workflow(workflow_name: str, params: dict | None = None, source: str = "unknown", dry_run: bool = True):
    template = _resolve_template(workflow_name)
    if template is None:
        return {"ok": False, "error": "unknown_workflow", "workflow_key": str(workflow_name or "").strip()}

    context = _load_context(params=params)
    run_id = _persist_workflow_start(
        template.workflow_key,
        source=source,
        payload={"params": dict(params or {}), "dry_run": bool(dry_run), "context": context},
    )
    emit_event(
        "workflow.started",
        source=source,
        payload={"workflow_key": template.workflow_key, "run_id": run_id, "dry_run": bool(dry_run)},
    )

    steps = []
    success_count = 0
    for step in template.steps:
        result = _execute_step(step, context=context, dry_run=dry_run)
        steps.append(result)
        if result["ok"]:
            success_count += 1
            emit_event(
                "workflow.step_completed",
                source=template.workflow_key,
                payload={"workflow_key": template.workflow_key, "run_id": run_id, "step_id": result["id"], "label": result["label"]},
                apply_rules=False,
            )

    step_count = len(steps)
    if success_count == step_count:
        status = "completed"
    elif success_count > 0:
        status = "partial"
    else:
        status = "failed"

    summary = (
        f"{template.title} finished with {success_count} of {step_count} steps complete."
    )
    payload = {
        "template": template.as_dict(),
        "steps": steps,
        "context": context,
        "dry_run": bool(dry_run),
    }
    _persist_workflow_finish(run_id, status=status, step_count=step_count, success_count=success_count, summary=summary, payload=payload)
    emit_event(
        f"workflow.{status}",
        source=source,
        payload={"workflow_key": template.workflow_key, "run_id": run_id, "summary": summary},
        apply_rules=False,
    )
    return {
        "ok": status != "failed",
        "id": run_id,
        "workflow_key": template.workflow_key,
        "title": template.title,
        "status": status,
        "summary": summary,
        "step_count": step_count,
        "success_count": success_count,
        "steps": steps,
        "dry_run": bool(dry_run),
    }

