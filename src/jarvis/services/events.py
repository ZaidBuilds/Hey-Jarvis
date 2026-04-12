"""
Durable event bus and lightweight trigger rules for platform workflows.
"""

from __future__ import annotations

import json
from datetime import datetime

from jarvis.database.memory_db import get_connection


def _now():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def _payload_to_text(payload):
    try:
        return json.dumps(payload or {}, ensure_ascii=True)
    except TypeError:
        return json.dumps({"value": str(payload)}, ensure_ascii=True)


def _payload_from_text(value):
    if not value:
        return {}
    try:
        payload = json.loads(value)
    except (TypeError, ValueError):
        return {}
    return payload if isinstance(payload, dict) else {}


def _event_label(event_type: str, payload: dict) -> str:
    if event_type == "workflow.suggested":
        workflow_key = str(payload.get("workflow_key") or "workflow").replace("_", " ")
        return f"Workflow suggested: {workflow_key}"
    if event_type == "workflow.completed":
        workflow_key = str(payload.get("workflow_key") or "workflow").replace("_", " ")
        return f"Workflow completed: {workflow_key}"
    if event_type == "workflow.started":
        workflow_key = str(payload.get("workflow_key") or "workflow").replace("_", " ")
        return f"Workflow started: {workflow_key}"
    if event_type.startswith("planner."):
        label = payload.get("title") or payload.get("task") or payload.get("text") or payload.get("label")
        if label:
            return f"{event_type.replace('.', ' ')}: {label}"
    if event_type.startswith("integration."):
        provider = payload.get("provider") or "provider"
        action = payload.get("action") or "action"
        return f"{provider}: {action}"
    if event_type.startswith("client."):
        client = payload.get("client_id") or payload.get("label") or "client"
        return f"{event_type.replace('.', ' ')}: {client}"
    return event_type.replace(".", " ")


def _row_to_event(row):
    payload = _payload_from_text(row["payload"])
    return {
        "id": row["id"],
        "event_type": row["event_type"],
        "source": row["source"] or "runtime",
        "payload": payload,
        "label": _event_label(row["event_type"], payload),
        "created_at": row["created_at"],
    }


def emit_event(event_type: str, source: str = "runtime", payload: dict | None = None, apply_rules: bool = True):
    clean_event_type = str(event_type or "").strip()
    if not clean_event_type:
        raise ValueError("missing_event_type")

    conn = get_connection()
    try:
        cursor = conn.execute(
            """
            INSERT INTO automation_events (event_type, source, payload, created_at)
            VALUES (?, ?, ?, ?)
            """,
            (
                clean_event_type,
                str(source or "runtime").strip() or "runtime",
                _payload_to_text(payload),
                _now(),
            ),
        )
        event_id = int(cursor.lastrowid)
        conn.commit()
        row = conn.execute(
            """
            SELECT id, event_type, source, payload, created_at
            FROM automation_events
            WHERE id = ?
            """,
            (event_id,),
        ).fetchone()
    finally:
        conn.close()

    event = _row_to_event(row)
    if apply_rules:
        _apply_builtin_rules(event)
    return event


def _apply_builtin_rules(event):
    event_type = event["event_type"]
    payload = event["payload"]

    if event_type == "planner.event_created":
        title = str(payload.get("title") or "").lower()
        if any(token in title for token in ("meeting", "call", "demo", "client", "interview")):
            emit_event(
                "workflow.suggested",
                source="event_rules",
                payload={
                    "workflow_key": "meeting_prep",
                    "reason": f"Meeting event detected for {payload.get('title')}.",
                    "from_event": event_type,
                },
                apply_rules=False,
            )

    if event_type == "planner.reminder_created":
        task = str(payload.get("task") or "").lower()
        if any(token in task for token in ("follow up", "client", "proposal", "outreach")):
            emit_event(
                "workflow.suggested",
                source="event_rules",
                payload={
                    "workflow_key": "client_follow_up",
                    "reason": f"Reminder looks like follow-up work: {payload.get('task')}.",
                    "from_event": event_type,
                },
                apply_rules=False,
            )

    if event_type == "planner.task_created":
        text = str(payload.get("text") or "").lower()
        if any(token in text for token in ("research", "compare", "investigate")):
            emit_event(
                "workflow.suggested",
                source="event_rules",
                payload={
                    "workflow_key": "research_brief",
                    "reason": f"Task suggests research work: {payload.get('text')}.",
                    "from_event": event_type,
                },
                apply_rules=False,
            )


def list_recent_events(limit: int = 12, event_type: str | None = None):
    conn = get_connection()
    try:
        params = []
        query = """
            SELECT id, event_type, source, payload, created_at
            FROM automation_events
        """
        if event_type:
            query += " WHERE event_type = ?"
            params.append(str(event_type).strip())
        query += " ORDER BY id DESC LIMIT ?"
        params.append(max(1, min(int(limit or 12), 100)))
        rows = conn.execute(query, params).fetchall()
        return [_row_to_event(row) for row in rows]
    finally:
        conn.close()


def get_event_snapshot(limit: int = 12, window_hours: int = 24):
    conn = get_connection()
    try:
        hours = max(1, min(int(window_hours or 24), 168))
        total_row = conn.execute(
            """
            SELECT COUNT(*) as total
            FROM automation_events
            WHERE created_at >= datetime('now', ?)
            """,
            (f"-{hours} hours",),
        ).fetchone()
        type_rows = conn.execute(
            """
            SELECT event_type, COUNT(*) as count
            FROM automation_events
            WHERE created_at >= datetime('now', ?)
            GROUP BY event_type
            ORDER BY count DESC, event_type ASC
            LIMIT 6
            """,
            (f"-{hours} hours",),
        ).fetchall()
    finally:
        conn.close()

    items = list_recent_events(limit=limit)
    return {
        "summary": {
            "window_hours": hours,
            "recent_event_count": int(total_row["total"] or 0) if total_row else 0,
            "top_event_types": [
                {"event_type": row["event_type"], "count": int(row["count"] or 0)}
                for row in type_rows
            ],
        },
        "items": items,
    }
