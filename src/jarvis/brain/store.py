"""
Persistent store for operator tasks, steps, artifacts, and approvals.
"""

from __future__ import annotations

import json

from jarvis.database.memory_db import get_connection


FINAL_TASK_STATUSES = {"completed", "failed", "cancelled"}


def _json_text(value) -> str | None:
    if value is None:
        return None
    return json.dumps(value, ensure_ascii=True)


def _json_value(value):
    if not value:
        return None
    try:
        return json.loads(value)
    except (TypeError, ValueError):
        return None


def _emit(event_type: str, source="operator", payload=None):
    try:
        from jarvis.services.events import emit_event

        emit_event(event_type, source=source, payload=payload or {}, apply_rules=False)
    except Exception:
        pass


def _task_row_to_dict(row):
    return {
        "id": row["id"],
        "goal": row["goal"],
        "source": row["source"] or "unknown",
        "status": row["status"] or "unknown",
        "assigned_agent": row["assigned_agent"] or "central_operator",
        "parent_task_id": row["parent_task_id"],
        "client_id": row["client_id"],
        "client_host": row["client_host"],
        "compatibility_mode": bool(row["compatibility_mode"]),
        "summary": row["summary"] or "",
        "error": row["error"],
        "payload": _json_value(row["payload"]) or {},
        "result_payload": _json_value(row["result_payload"]) or {},
        "created_at": row["created_at"],
        "started_at": row["started_at"],
        "finished_at": row["finished_at"],
    }


def _step_row_to_dict(row):
    return {
        "id": row["id"],
        "task_run_id": row["task_run_id"],
        "parent_step_id": row["parent_step_id"],
        "step_index": int(row["step_index"] or 0),
        "step_type": row["step_type"],
        "title": row["title"],
        "status": row["status"] or "pending",
        "agent_id": row["agent_id"],
        "tool_name": row["tool_name"],
        "input_payload": _json_value(row["input_payload"]) or {},
        "output_payload": _json_value(row["output_payload"]) or {},
        "error": row["error"],
        "approval_request_id": row["approval_request_id"],
        "created_at": row["created_at"],
        "started_at": row["started_at"],
        "finished_at": row["finished_at"],
    }


def _artifact_row_to_dict(row):
    return {
        "id": row["id"],
        "task_run_id": row["task_run_id"],
        "step_id": row["step_id"],
        "artifact_type": row["artifact_type"],
        "label": row["label"],
        "path": row["path"],
        "content_text": row["content_text"],
        "payload": _json_value(row["payload"]) or {},
        "created_at": row["created_at"],
    }


def _approval_row_to_dict(row):
    return {
        "id": row["id"],
        "task_run_id": row["task_run_id"],
        "step_id": row["step_id"],
        "approval_type": row["approval_type"],
        "action_name": row["action_name"],
        "status": row["status"] or "pending",
        "reason": row["reason"] or "",
        "requested_payload": _json_value(row["requested_payload"]) or {},
        "requested_by": row["requested_by"] or "central_operator",
        "decided_by": row["decided_by"],
        "decision_note": row["decision_note"],
        "created_at": row["created_at"],
        "decided_at": row["decided_at"],
    }


def create_task_run(
    goal: str,
    source="unknown",
    assigned_agent="central_operator",
    parent_task_id=None,
    client_id=None,
    client_host=None,
    compatibility_mode=False,
    payload=None,
):
    conn = get_connection()
    try:
        cursor = conn.execute(
            """
            INSERT INTO task_runs (
                goal, source, status, assigned_agent, parent_task_id, client_id, client_host,
                compatibility_mode, payload
            )
            VALUES (?, ?, 'queued', ?, ?, ?, ?, ?, ?)
            """,
            (
                str(goal or "").strip(),
                str(source or "unknown").strip() or "unknown",
                str(assigned_agent or "central_operator").strip() or "central_operator",
                parent_task_id,
                client_id,
                client_host,
                int(bool(compatibility_mode)),
                _json_text(payload or {}),
            ),
        )
        task_id = int(cursor.lastrowid)
        conn.commit()
    finally:
        conn.close()
    _emit("operator.task_created", source=source, payload={"task_id": task_id, "assigned_agent": assigned_agent})
    return get_task_run(task_id)


def update_task_run(task_id: int, **updates):
    fields = []
    params = []
    for key in ("status", "assigned_agent", "summary", "error"):
        if key in updates:
            fields.append(f"{key} = ?")
            params.append(updates.get(key))
    if "payload" in updates:
        fields.append("payload = ?")
        params.append(_json_text(updates.get("payload") or {}))
    if "result_payload" in updates:
        fields.append("result_payload = ?")
        params.append(_json_text(updates.get("result_payload") or {}))
    if updates.get("mark_started"):
        fields.append("started_at = COALESCE(started_at, CURRENT_TIMESTAMP)")
    if updates.get("mark_finished"):
        fields.append("finished_at = CURRENT_TIMESTAMP")
    if not fields:
        return get_task_run(task_id)

    conn = get_connection()
    try:
        conn.execute(
            f"UPDATE task_runs SET {', '.join(fields)} WHERE id = ?",
            (*params, int(task_id)),
        )
        conn.commit()
    finally:
        conn.close()
    task = get_task_run(task_id)
    _emit("operator.task_updated", source=task["source"], payload={"task_id": task_id, "status": task["status"]})
    return task


def get_task_run(task_id: int):
    conn = get_connection()
    try:
        row = conn.execute(
            """
            SELECT id, goal, source, status, assigned_agent, parent_task_id, client_id, client_host,
                   compatibility_mode, summary, error, payload, result_payload,
                   created_at, started_at, finished_at
            FROM task_runs
            WHERE id = ?
            """,
            (int(task_id),),
        ).fetchone()
        return _task_row_to_dict(row) if row else None
    finally:
        conn.close()


def get_task_runs(task_ids: list[int]):
    if not task_ids:
        return []
    conn = get_connection()
    try:
        placeholders = ', '.join(['?'] * len(task_ids))
        query = f"""
            SELECT id, goal, source, status, assigned_agent, parent_task_id, client_id, client_host,
                   compatibility_mode, summary, error, payload, result_payload,
                   created_at, started_at, finished_at
            FROM task_runs
            WHERE id IN ({placeholders})
        """
        rows = conn.execute(query, tuple(task_ids)).fetchall()
        return [_task_row_to_dict(row) for row in rows]
    finally:
        conn.close()



def get_task_runs(task_ids: list[int]):
    if not task_ids:
        return []
    conn = get_connection()
    try:
        placeholders = ', '.join(['?'] * len(task_ids))
        query = f"""
            SELECT id, goal, source, status, assigned_agent, parent_task_id, client_id, client_host,
                   compatibility_mode, summary, error, payload, result_payload,
                   created_at, started_at, finished_at
            FROM task_runs
            WHERE id IN ({placeholders})
        """
        rows = conn.execute(query, tuple(task_ids)).fetchall()
        return [_task_row_to_dict(row) for row in rows]
    finally:
        conn.close()

def list_task_runs(limit=10, status=None):
    conn = get_connection()
    try:
        params = []
        query = """
            SELECT id, goal, source, status, assigned_agent, parent_task_id, client_id, client_host,
                   compatibility_mode, summary, error, payload, result_payload,
                   created_at, started_at, finished_at
            FROM task_runs
        """
        if status:
            query += " WHERE status = ?"
            params.append(str(status).strip())
        query += " ORDER BY id DESC LIMIT ?"
        params.append(max(1, min(int(limit or 10), 100)))
        rows = conn.execute(query, params).fetchall()
        return [_task_row_to_dict(row) for row in rows]
    finally:
        conn.close()


def create_task_step(
    task_run_id: int,
    step_type: str,
    title: str,
    status="pending",
    parent_step_id=None,
    step_index=None,
    agent_id=None,
    tool_name=None,
    input_payload=None,
    output_payload=None,
    error=None,
    approval_request_id=None,
):
    conn = get_connection()
    try:
        if step_index is None:
            row = conn.execute(
                "SELECT COALESCE(MAX(step_index), 0) AS max_index FROM task_steps WHERE task_run_id = ?",
                (int(task_run_id),),
            ).fetchone()
            step_index = int(row["max_index"] or 0) + 1
        cursor = conn.execute(
            """
            INSERT INTO task_steps (
                task_run_id, parent_step_id, step_index, step_type, title, status, agent_id,
                tool_name, input_payload, output_payload, error, approval_request_id,
                started_at, finished_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                int(task_run_id),
                parent_step_id,
                int(step_index),
                str(step_type or "message").strip() or "message",
                str(title or "step").strip() or "step",
                str(status or "pending").strip() or "pending",
                agent_id,
                tool_name,
                _json_text(input_payload or {}),
                _json_text(output_payload or {}),
                error,
                approval_request_id,
                None,
                None,
            ),
        )
        step_id = int(cursor.lastrowid)
        conn.commit()
    finally:
        conn.close()
    if status == "running":
        return update_task_step(step_id, mark_started=True)
    if status in {"completed", "failed", "cancelled"}:
        return update_task_step(step_id, mark_finished=True)
    return get_task_step(step_id)


def update_task_step(step_id: int, **updates):
    fields = []
    params = []
    for key in ("status", "title", "agent_id", "tool_name", "error", "approval_request_id"):
        if key in updates:
            fields.append(f"{key} = ?")
            params.append(updates.get(key))
    if "input_payload" in updates:
        fields.append("input_payload = ?")
        params.append(_json_text(updates.get("input_payload") or {}))
    if "output_payload" in updates:
        fields.append("output_payload = ?")
        params.append(_json_text(updates.get("output_payload") or {}))
    if updates.get("mark_started"):
        fields.append("started_at = COALESCE(started_at, CURRENT_TIMESTAMP)")
    if updates.get("mark_finished"):
        fields.append("finished_at = CURRENT_TIMESTAMP")
    if not fields:
        return get_task_step(step_id)
    conn = get_connection()
    try:
        conn.execute(
            f"UPDATE task_steps SET {', '.join(fields)} WHERE id = ?",
            (*params, int(step_id)),
        )
        conn.commit()
    finally:
        conn.close()
    return get_task_step(step_id)


def get_task_step(step_id: int):
    conn = get_connection()
    try:
        row = conn.execute(
            """
            SELECT id, task_run_id, parent_step_id, step_index, step_type, title, status,
                   agent_id, tool_name, input_payload, output_payload, error,
                   approval_request_id, created_at, started_at, finished_at
            FROM task_steps
            WHERE id = ?
            """,
            (int(step_id),),
        ).fetchone()
        return _step_row_to_dict(row) if row else None
    finally:
        conn.close()


def list_task_steps(task_id: int):
    conn = get_connection()
    try:
        rows = conn.execute(
            """
            SELECT id, task_run_id, parent_step_id, step_index, step_type, title, status,
                   agent_id, tool_name, input_payload, output_payload, error,
                   approval_request_id, created_at, started_at, finished_at
            FROM task_steps
            WHERE task_run_id = ?
            ORDER BY step_index ASC, id ASC
            """,
            (int(task_id),),
        ).fetchall()
        return [_step_row_to_dict(row) for row in rows]
    finally:
        conn.close()


def create_task_artifact(task_run_id: int, artifact_type: str, label: str, step_id=None, path=None, content_text=None, payload=None):
    conn = get_connection()
    try:
        cursor = conn.execute(
            """
            INSERT INTO task_artifacts (task_run_id, step_id, artifact_type, label, path, content_text, payload)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                int(task_run_id),
                step_id,
                str(artifact_type or "text").strip() or "text",
                str(label or "artifact").strip() or "artifact",
                path,
                content_text,
                _json_text(payload or {}),
            ),
        )
        artifact_id = int(cursor.lastrowid)
        conn.commit()
    finally:
        conn.close()
    artifact = get_task_artifact(artifact_id)
    _emit("operator.artifact_created", source="operator", payload={"task_id": task_run_id, "artifact_id": artifact_id})
    return artifact


def get_task_artifact(artifact_id: int):
    conn = get_connection()
    try:
        row = conn.execute(
            """
            SELECT id, task_run_id, step_id, artifact_type, label, path, content_text, payload, created_at
            FROM task_artifacts
            WHERE id = ?
            """,
            (int(artifact_id),),
        ).fetchone()
        return _artifact_row_to_dict(row) if row else None
    finally:
        conn.close()


def list_task_artifacts(task_id: int, limit=50):
    conn = get_connection()
    try:
        rows = conn.execute(
            """
            SELECT id, task_run_id, step_id, artifact_type, label, path, content_text, payload, created_at
            FROM task_artifacts
            WHERE task_run_id = ?
            ORDER BY id DESC
            LIMIT ?
            """,
            (int(task_id), max(1, min(int(limit or 50), 200))),
        ).fetchall()
        return [_artifact_row_to_dict(row) for row in rows]
    finally:
        conn.close()


def get_artifacts_for_tasks(task_ids: list[int]):
    if not task_ids:
        return []
    conn = get_connection()
    try:
        placeholders = ', '.join(['?'] * len(task_ids))
        query = f"""
            SELECT id, task_run_id, step_id, artifact_type, label, path, content_text, payload, created_at
            FROM task_artifacts
            WHERE task_run_id IN ({placeholders})
            ORDER BY id DESC
        """
        rows = conn.execute(query, tuple(task_ids)).fetchall()
        return [_artifact_row_to_dict(row) for row in rows]
    finally:
        conn.close()



def get_artifacts_for_tasks(task_ids: list[int]):
    if not task_ids:
        return []
    conn = get_connection()
    try:
        placeholders = ', '.join(['?'] * len(task_ids))
        query = f"""
            SELECT id, task_run_id, step_id, artifact_type, label, path, content_text, payload, created_at
            FROM task_artifacts
            WHERE task_run_id IN ({placeholders})
            ORDER BY id DESC
        """
        rows = conn.execute(query, tuple(task_ids)).fetchall()
        return [_artifact_row_to_dict(row) for row in rows]
    finally:
        conn.close()

def create_approval_request(task_run_id: int, step_id: int, approval_type: str, action_name: str, reason: str, requested_payload=None, requested_by="central_operator"):
    conn = get_connection()
    try:
        cursor = conn.execute(
            """
            INSERT INTO approval_requests (
                task_run_id, step_id, approval_type, action_name, status, reason,
                requested_payload, requested_by
            )
            VALUES (?, ?, ?, ?, 'pending', ?, ?, ?)
            """,
            (
                int(task_run_id),
                int(step_id),
                str(approval_type or "manual").strip() or "manual",
                str(action_name or "action").strip() or "action",
                str(reason or "").strip(),
                _json_text(requested_payload or {}),
                str(requested_by or "central_operator").strip() or "central_operator",
            ),
        )
        approval_id = int(cursor.lastrowid)
        conn.commit()
    finally:
        conn.close()
    approval = get_approval_request(approval_id)
    _emit("operator.approval_requested", source="operator", payload={"task_id": task_run_id, "approval_id": approval_id})
    return approval


def resolve_approval_request(approval_id: int, decision: str, decided_by="local_operator", decision_note=None):
    clean_decision = str(decision or "").strip().lower()
    if clean_decision not in {"approved", "rejected"}:
        raise ValueError("invalid_approval_decision")
    conn = get_connection()
    try:
        conn.execute(
            """
            UPDATE approval_requests
            SET status = ?, decided_by = ?, decision_note = ?, decided_at = CURRENT_TIMESTAMP
            WHERE id = ?
            """,
            (
                clean_decision,
                str(decided_by or "local_operator").strip() or "local_operator",
                str(decision_note or "").strip() or None,
                int(approval_id),
            ),
        )
        conn.commit()
    finally:
        conn.close()
    approval = get_approval_request(approval_id)
    _emit("operator.approval_resolved", source="operator", payload={"task_id": approval["task_run_id"], "approval_id": approval_id, "status": approval["status"]})
    return approval


def get_approval_request(approval_id: int):
    conn = get_connection()
    try:
        row = conn.execute(
            """
            SELECT id, task_run_id, step_id, approval_type, action_name, status, reason,
                   requested_payload, requested_by, decided_by, decision_note, created_at, decided_at
            FROM approval_requests
            WHERE id = ?
            """,
            (int(approval_id),),
        ).fetchone()
        return _approval_row_to_dict(row) if row else None
    finally:
        conn.close()



def get_approvals_for_tasks(task_ids: list[int]):
    if not task_ids:
        return []
    conn = get_connection()
    try:
        placeholders = ', '.join(['?'] * len(task_ids))
        query = f"""
            SELECT id, task_run_id, status
            FROM approval_requests
            WHERE task_run_id IN ({placeholders})
        """
        rows = conn.execute(query, tuple(task_ids)).fetchall()
        return [dict(row) for row in rows]
    finally:
        conn.close()

def list_approval_requests(task_id=None, status=None, limit=20):
    conn = get_connection()
    try:
        clauses = []
        params = []
        if task_id is not None:
            clauses.append("task_run_id = ?")
            params.append(int(task_id))
        if status:
            clauses.append("status = ?")
            params.append(str(status).strip())
        query = """
            SELECT id, task_run_id, step_id, approval_type, action_name, status, reason,
                   requested_payload, requested_by, decided_by, decision_note, created_at, decided_at
            FROM approval_requests
        """
        if clauses:
            query += " WHERE " + " AND ".join(clauses)
        query += " ORDER BY id DESC LIMIT ?"
        params.append(max(1, min(int(limit or 20), 200)))
        rows = conn.execute(query, params).fetchall()
        return [_approval_row_to_dict(row) for row in rows]
    finally:
        conn.close()


def get_task_snapshot(task_id: int):
    task = get_task_run(task_id)
    if task is None:
        return None
    return {
        "task": task,
        "steps": list_task_steps(task_id),
        "approvals": list_approval_requests(task_id=task_id, limit=50),
        "artifacts": list_task_artifacts(task_id, limit=50),
    }


def get_pending_approval_count():
    conn = get_connection()
    try:
        row = conn.execute("SELECT COUNT(*) AS count FROM approval_requests WHERE status = 'pending'").fetchone()
        return int(row["count"] or 0)
    finally:
        conn.close()

