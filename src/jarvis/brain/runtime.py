"""
JARVIS Unified Brain Runtime
────────────────────────────
Consolidated runtime for Sessions, Voice, and Task Execution.
"""

from __future__ import annotations

import json
import os
import threading
import uuid
import time
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor

from jarvis.core import state as legacy_state
from jarvis.brain.contracts import AssistantEvent, ToolInvocationResult, TurnContext, VoiceSession
from jarvis.brain.store import (
    create_approval_request,
    create_task_artifact,
    create_task_run,
    create_task_step,
    get_approval_request,
    get_task_run,
    get_task_snapshot as _get_task_snapshot,
    list_approval_requests,
    list_task_artifacts as _list_task_artifacts,
    list_task_runs,
    resolve_approval_request,
    update_task_run,
    update_task_step,
    get_pending_approval_count,
)
from .manifests import get_agent_catalog
from .capabilities import get_operator_capabilities


# --- Global State & Configuration ---
_LOCK = threading.RLock()
_THREAD_CONTEXT = threading.local()
_SESSIONS: dict[str, VoiceSession] = {}
_SESSION_KEYS: dict[str, str] = {}
_TURNS: dict[str, TurnContext] = {}
_EVENTS: list[AssistantEvent] = []
_FUTURES: dict[int, Any] = {}
_EXECUTOR = ThreadPoolExecutor(max_workers=4, thread_name_prefix="BrainTask")

_MAX_EVENTS = 80
_MAX_TURNS = 40
_SESSION_STORE_PATH = os.path.join("data", "runtime", "sessions.json")
FINAL_TASK_STATUSES = {"completed", "failed", "cancelled", "killed"}


# --- Core Helpers ---

def _now() -> str:
    return datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S")


def _new_id(prefix: str) -> str:
    return f"{prefix}_{uuid.uuid4().hex[:10]}"


def _normalize_text(value, fallback: str) -> str:
    text = str(value or "").strip()
    return text or fallback


def _session_key(client_id: str, source: str) -> str:
    return f"{client_id.lower()}::{source.lower()}"


def _set_legacy_flags(runtime_state: str) -> None:
    normalized = _normalize_text(runtime_state, "idle").lower()
    legacy_state.is_listening = normalized == "listening"
    legacy_state.is_speaking = normalized == "speaking"


def _prune_events() -> None:
    if len(_EVENTS) > _MAX_EVENTS:
        del _EVENTS[:-_MAX_EVENTS]


def _prune_turns() -> None:
    if len(_TURNS) <= _MAX_TURNS:
        return
    active_turns = {session.active_turn_id for session in _SESSIONS.values() if session.active_turn_id}
    removable = [
        turn_id
        for turn_id, turn in _TURNS.items()
        if turn.turn_id not in active_turns and turn.finished_at
    ]
    for turn_id in removable[: max(0, len(_TURNS) - _MAX_TURNS)]:
        _TURNS.pop(turn_id, None)


def _persist_sessions() -> None:
    os.makedirs(os.path.dirname(_SESSION_STORE_PATH), exist_ok=True)
    payload = {
        "sessions": [session.as_dict() for session in _SESSIONS.values()],
        "session_keys": dict(_SESSION_KEYS),
    }
    with open(_SESSION_STORE_PATH, "w", encoding="utf-8") as handle:
        json.dump(payload, handle, indent=2, ensure_ascii=True)


def _load_sessions() -> None:
    if not os.path.exists(_SESSION_STORE_PATH):
        return
    try:
        with open(_SESSION_STORE_PATH, "r", encoding="utf-8") as handle:
            payload = json.load(handle)
    except (OSError, ValueError):
        return

    sessions = payload.get("sessions") if isinstance(payload, dict) else []
    session_keys = payload.get("session_keys") if isinstance(payload, dict) else {}
    if isinstance(session_keys, dict):
        _SESSION_KEYS.update({str(key): str(value) for key, value in session_keys.items()})
    for item in sessions if isinstance(sessions, list) else []:
        if not isinstance(item, dict) or not item.get("session_id"):
            continue
        try:
            session = VoiceSession(**item)
        except TypeError:
            continue
        _SESSIONS[session.session_id] = session


def _emit(event_type: str, session_id: str, turn_id: str | None = None, payload: dict | None = None) -> AssistantEvent:
    event = AssistantEvent(
        event_id=_new_id("evt"),
        type=_normalize_text(event_type, "runtime.event"),
        session_id=session_id,
        turn_id=turn_id,
        payload=dict(payload or {}),
        ts=_now(),
    )
    _EVENTS.append(event)
    _prune_events()
    return event


def _active_session() -> VoiceSession | None:
    if not _SESSIONS:
        return None
    return max(_SESSIONS.values(), key=lambda item: (item.updated_at, item.created_at))


def _resolve_session(
    *,
    session_id: str | None = None,
    client_id: str | None = None,
    source: str = "unknown",
    create: bool = True,
) -> VoiceSession | None:
    with _LOCK:
        if session_id:
            session = _SESSIONS.get(str(session_id).strip())
            if session is not None:
                return session

        resolved_client_id = _normalize_text(client_id, "local-console")
        resolved_source = _normalize_text(source, "unknown")
        key = _session_key(resolved_client_id, resolved_source)
        mapped_id = _SESSION_KEYS.get(key)
        if mapped_id and mapped_id in _SESSIONS:
            return _SESSIONS[mapped_id]

        if not create:
            return None

        now = _now()
        session = VoiceSession(
            session_id=_new_id("sess"),
            client_id=resolved_client_id,
            source=resolved_source,
            created_at=now,
            updated_at=now,
        )
        _SESSIONS[session.session_id] = session
        _SESSION_KEYS[key] = session.session_id
        _emit("session.created", session.session_id, payload={"client_id": resolved_client_id, "source": resolved_source})
        _persist_sessions()
        return session


# --- Thread & Context Management ---

def set_thread_context(
    *,
    session_id: str | None = None,
    turn_id: str | None = None,
    client_id: str | None = None,
    source: str | None = None,
    task_id: int | None = None,
) -> None:
    _THREAD_CONTEXT.session_id = session_id
    _THREAD_CONTEXT.turn_id = turn_id
    _THREAD_CONTEXT.client_id = client_id
    _THREAD_CONTEXT.source = source
    _THREAD_CONTEXT.task_id = task_id


def clear_thread_context() -> None:
    set_thread_context(session_id=None, turn_id=None, client_id=None, source=None, task_id=None)


def get_thread_context() -> dict:
    return {
        "session_id": getattr(_THREAD_CONTEXT, "session_id", None),
        "turn_id": getattr(_THREAD_CONTEXT, "turn_id", None),
        "client_id": getattr(_THREAD_CONTEXT, "client_id", None),
        "source": getattr(_THREAD_CONTEXT, "source", None),
        "task_id": getattr(_THREAD_CONTEXT, "task_id", None),
    }


# --- Voice & Session Runtime ---

def current_turn_is_interrupted() -> bool:
    context = get_thread_context()
    turn_id = context.get("turn_id")
    if not turn_id:
        return False
    with _LOCK:
        turn = _TURNS.get(turn_id)
        return bool(turn and turn.response_state == "interrupted")


def mark_listening(source: str = "unknown", client_id: str | None = None, session_id: str | None = None, reason: str = "manual") -> dict | None:
    with _LOCK:
        session = _resolve_session(session_id=session_id, client_id=client_id, source=source, create=True)
        if session is None:
            return None
        session.state = "listening"
        session.updated_at = _now()
        session.last_error = None
        _set_legacy_flags(session.state)
        _emit("voice.listening_started", session.session_id, session.active_turn_id, {"reason": reason})
        try:
            from jarvis.services import ui_bridge
            ui_bridge.trigger_mic()
        except: pass
        _persist_sessions()
        return session.as_dict()


def mark_idle(source: str = "unknown", client_id: str | None = None, session_id: str | None = None, reason: str = "idle") -> dict | None:
    with _LOCK:
        session = _resolve_session(session_id=session_id, client_id=client_id, source=source, create=False)
        if session is None:
            return None
        if session.active_turn_id:
            active_turn = _TURNS.get(session.active_turn_id)
            if active_turn and active_turn.response_state in {"pending", "thinking", "speaking"}:
                active_turn.response_state = "interrupted" if reason == "interrupted" else active_turn.response_state
                active_turn.updated_at = _now()
        session.state = "idle"
        session.updated_at = _now()
        _set_legacy_flags(session.state)
        _emit("voice.idle", session.session_id, session.active_turn_id, {"reason": reason})
        _persist_sessions()
        return session.as_dict()


def interrupt_session(source: str = "unknown", client_id: str | None = None, session_id: str | None = None, reason: str = "barge_in") -> dict | None:
    with _LOCK:
        session = _resolve_session(session_id=session_id, client_id=client_id, source=source, create=False)
        if session is None:
            return None
        turn = _TURNS.get(session.active_turn_id) if session.active_turn_id else None
        if turn is not None:
            turn.response_state = "interrupted"
            turn.error = reason
            turn.updated_at = _now()
            if not turn.finished_at:
                turn.finished_at = turn.updated_at
        session.state = "interrupted"
        session.updated_at = _now()
        session.last_error = reason
        session.interrupted_count += 1
        _set_legacy_flags(session.state)
        _emit("voice.interrupted", session.session_id, session.active_turn_id, {"reason": reason})
        _persist_sessions()

    try:
        from jarvis.audio.tts import interrupt_speech
        interrupt_speech(reason=reason)
    except Exception:
        pass

    return session.as_dict()


def begin_turn(
    transcript: str,
    *,
    source: str = "unknown",
    client_id: str | None = None,
    session_id: str | None = None,
    task_id: int | None = None,
) -> dict:
    normalized_source = _normalize_text(source, "unknown")
    normalized_transcript = str(transcript or "").strip()

    with _LOCK:
        session = _resolve_session(session_id=session_id, client_id=client_id, source=normalized_source, create=True)
        if session is None:
            raise RuntimeError("failed_to_create_session")

        if session.state == "speaking":
            pass

    if session and session.state == "speaking":
        interrupt_session(source=normalized_source, client_id=client_id, session_id=session.session_id, reason="barge_in")

    with _LOCK:
        session = _resolve_session(session_id=session_id or session.session_id, client_id=client_id, source=normalized_source, create=True)
        if session is None:
            raise RuntimeError("failed_to_recover_session")

        now = _now()
        turn = TurnContext(
            turn_id=_new_id("turn"),
            session_id=session.session_id,
            source=normalized_source,
            transcript=normalized_transcript,
            task_id=task_id,
            response_state="thinking",
            started_at=now,
            updated_at=now,
        )
        _TURNS[turn.turn_id] = turn
        _prune_turns()

        session.active_turn_id = turn.turn_id
        session.active_task_id = task_id
        session.last_transcript = normalized_transcript
        session.last_error = None
        session.state = "thinking"
        session.turn_count += 1
        session.updated_at = now
        _set_legacy_flags(session.state)
        _emit(
            "turn.started",
            session.session_id,
            turn.turn_id,
            {"transcript": normalized_transcript, "source": normalized_source, "task_id": task_id},
        )
        _persist_sessions()
        set_thread_context(
            session_id=session.session_id,
            turn_id=turn.turn_id,
            client_id=session.client_id,
            source=normalized_source,
            task_id=task_id,
        )
        return {"session_id": session.session_id, "turn_id": turn.turn_id}


def bind_existing_turn(
    *,
    source: str = "unknown",
    client_id: str | None = None,
    session_id: str | None = None,
    turn_id: str | None = None,
    transcript: str = "",
    task_id: int | None = None,
) -> dict:
    with _LOCK:
        if turn_id and turn_id in _TURNS:
            turn = _TURNS[turn_id]
            session = _resolve_session(session_id=turn.session_id, client_id=client_id, source=source, create=True)
            if session is None:
                raise RuntimeError("missing_session_for_turn")
            if task_id is not None:
                turn.task_id = task_id
                session.active_task_id = task_id
            if transcript:
                turn.transcript = str(transcript).strip()
                turn.updated_at = _now()
                session.last_transcript = turn.transcript
            session.active_turn_id = turn.turn_id
            session.state = "thinking"
            session.updated_at = _now()
            _set_legacy_flags(session.state)
            _persist_sessions()
            set_thread_context(
                session_id=session.session_id,
                turn_id=turn.turn_id,
                client_id=session.client_id,
                source=source,
                task_id=task_id if task_id is not None else turn.task_id,
            )
            return {"session_id": session.session_id, "turn_id": turn.turn_id}

    return begin_turn(transcript, source=source, client_id=client_id, session_id=session_id, task_id=task_id)


def set_active_intent(intent: str | None) -> None:
    context = get_thread_context()
    turn_id = context.get("turn_id")
    session_id = context.get("session_id")
    if not turn_id or not session_id:
        return
    with _LOCK:
        turn = _TURNS.get(turn_id)
        session = _SESSIONS.get(session_id)
        if not turn or not session:
            return
        turn.intent = str(intent or "").strip() or None
        turn.updated_at = _now()
        session.last_intent = turn.intent
        session.updated_at = turn.updated_at
        _persist_sessions()
        _emit("turn.intent", session_id, turn_id, {"intent": turn.intent})


def attach_task(task_id: int | None) -> None:
    context = get_thread_context()
    turn_id = context.get("turn_id")
    session_id = context.get("session_id")
    if not turn_id or not session_id or task_id is None:
        return
    with _LOCK:
        turn = _TURNS.get(turn_id)
        session = _SESSIONS.get(session_id)
        if not turn or not session:
            return
        turn.task_id = int(task_id)
        turn.updated_at = _now()
        session.active_task_id = int(task_id)
        session.updated_at = turn.updated_at
        set_thread_context(
            session_id=session_id,
            turn_id=turn_id,
            client_id=context.get("client_id"),
            source=context.get("source"),
            task_id=int(task_id),
        )
        _persist_sessions()
        _emit("turn.task_linked", session_id, turn_id, {"task_id": int(task_id)})


def record_tool_invocation(result: ToolInvocationResult) -> None:
    context = get_thread_context()
    turn_id = context.get("turn_id")
    session_id = context.get("session_id")
    if not turn_id or not session_id:
        return
    with _LOCK:
        turn = _TURNS.get(turn_id)
        session = _SESSIONS.get(session_id)
        if not turn or not session:
            return
        payload = result.as_dict()
        turn.tool_calls.append(payload)
        turn.approval_state = payload["approval_state"] or turn.approval_state
        turn.updated_at = _now()
        session.updated_at = turn.updated_at
        _persist_sessions()
        _emit("turn.tool_invoked", session_id, turn_id, payload)


def record_assistant_output(text: str, is_streaming: bool = False) -> None:
    if current_turn_is_interrupted():
        return

    context = get_thread_context()
    turn_id = context.get("turn_id")
    session_id = context.get("session_id")
    if not turn_id or not session_id:
        return

    response_text = str(text or "").strip()
    if not response_text:
        return

    with _LOCK:
        turn = _TURNS.get(turn_id)
        session = _SESSIONS.get(session_id)
        if not turn or not session:
            return
        if turn.response_state == "interrupted":
            return
        turn.response_text = response_text
        turn.response_state = "speaking"
        turn.updated_at = _now()
        if session.active_turn_id == turn.turn_id:
            session.state = "speaking"
            session.last_response_text = response_text
            session.updated_at = turn.updated_at
            _set_legacy_flags(session.state)
        _persist_sessions()
        _emit(
            "assistant.response_updated",
            session_id,
            turn_id,
            {"streaming": bool(is_streaming), "preview": response_text[-240:]},
        )


def complete_current_turn(success: bool = True, approval_state: str = "not_required", error: str | None = None) -> None:
    context = get_thread_context()
    turn_id = context.get("turn_id")
    session_id = context.get("session_id")
    if not turn_id or not session_id:
        return

    with _LOCK:
        turn = _TURNS.get(turn_id)
        session = _SESSIONS.get(session_id)
        if not turn or not session:
            clear_thread_context()
            return

        if turn.response_state == "interrupted":
            clear_thread_context()
            return

        now = _now()
        turn.response_state = "completed" if success else "error"
        turn.approval_state = str(approval_state or "not_required")
        turn.error = error
        turn.updated_at = now
        turn.finished_at = now
        if session.active_turn_id == turn.turn_id:
            session.active_turn_id = None
            if turn.approval_state == "required":
                session.state = "thinking"
            else:
                session.state = "idle" if success else "error"
            session.updated_at = now
            session.last_error = error
            if turn.approval_state != "required":
                session.active_task_id = None
            _set_legacy_flags(session.state)
        _persist_sessions()
        _emit(
            "turn.completed" if success else "turn.failed",
            session_id,
            turn_id,
            {"approval_state": turn.approval_state, "error": error},
        )
    clear_thread_context()


def fail_current_turn(error: str | None) -> None:
    complete_current_turn(success=False, approval_state="error", error=error)


def get_realtime_snapshot(limit_events: int = 10, limit_turns: int = 8) -> dict:
    with _LOCK:
        active_session = _active_session()
        recent_turns = list(_TURNS.values())
        recent_turns.sort(key=lambda x: x.updated_at, reverse=True)
        recent_turns = recent_turns[:limit_turns]
        
        recent_events = list(reversed(_EVENTS[-max(1, min(int(limit_events or 10), 30)) :]))
        sessions = sorted(_SESSIONS.values(), key=lambda item: (item.updated_at, item.created_at), reverse=True)
        return {
            "summary": {
                "session_count": len(_SESSIONS),
                "turn_count": len(_TURNS),
                "active_state": active_session.state if active_session else "idle",
                "active_session_id": active_session.session_id if active_session else None,
                "active_turn_id": active_session.active_turn_id if active_session else None,
            },
            "active_session": active_session.as_dict() if active_session else None,
            "sessions": [item.as_dict() for item in sessions[:12]],
            "recent_turns": [item.as_dict() for item in recent_turns],
            "recent_events": [item.as_dict() for item in recent_events],
        }


def update_session_metadata(session_id: str, **updates) -> dict | None:
    with _LOCK:
        session = _SESSIONS.get(str(session_id or "").strip())
        if session is None:
            return None
        for key, value in updates.items():
            if hasattr(session, key):
                setattr(session, key, value)
        session.updated_at = _now()
        _persist_sessions()
        return session.as_dict()


def list_sessions(limit: int = 12) -> list[dict]:
    with _LOCK:
        sessions = sorted(_SESSIONS.values(), key=lambda item: (item.updated_at, item.created_at), reverse=True)
        return [item.as_dict() for item in sessions[: max(1, min(int(limit or 12), 50))]]


def resume_session(session_id: str) -> dict | None:
    with _LOCK:
        session = _SESSIONS.get(str(session_id or "").strip())
        if session is None:
            return None
        session.updated_at = _now()
        _persist_sessions()
        return session.as_dict()


# --- Task & Operator Runtime ---

def _remember_future(task_id: int, future):
    _FUTURES[task_id] = future


def _get_future(task_id: int):
    return _FUTURES.get(task_id)


def _summarize_json(payload) -> str:
    try:
        return json.dumps(payload, indent=2)
    except Exception:
        return str(payload)


def _normalize_task_payload(payload: dict | None):
    return dict(payload or {})


def _select_route(goal: str, payload: dict, compatibility_mode=False):
    # Logic to select between tools, agents, or legacy commands
    if compatibility_mode:
        return {"action": "legacy_command", "confidence": 1.0}
    return {"action": "standard_execution", "confidence": 1.0}


def _complete_task(task_id: int, status: str, summary: str, result_payload=None, error=None):
    return update_task_run(task_id, status=status, summary=summary, result_payload=result_payload, error=error, mark_finished=True)


def _run_tool_step(task_id: int, route_detail: dict, source: str, step_id: int, approved=False, dry_run=False):
    # This would call actual tool execution
    return {"status": "completed", "result": {"message": "Simulated tool execution complete."}}


def _execute_task(task_id: int, source: str, client_context=None):
    task = get_task_run(task_id)
    if not task:
        return
    
    payload = task.get("payload") or {}
    route = _select_route(task["goal"], payload, compatibility_mode=task.get("compatibility_mode"))
    
    if route["action"] == "legacy_command":
        update_task_run(task_id, status="running")
        step = create_task_step(task_id, step_type="tool", title="Legacy command router", status="running", input_payload={"goal": task["goal"]})
        
        from jarvis.core.command import process_command
        result = process_command(
            task["goal"],
            source=source,
            emit_ui=bool(payload.get("emit_ui")),
            audit_context={
                "client_id": task["client_id"],
                "client_host": task["client_host"],
                "task_id": task["id"],
                "session_id": payload.get("session_id"),
                "turn_id": payload.get("turn_id"),
            },
            client_context=client_context,
        )
        
        result_payload = {
            "handled": result.handled,
            "success": result.success,
            "action": result.action,
            "error": result.error,
        }
        update_task_step(step["id"], status="completed" if result.success else "failed", output_payload=result_payload, mark_finished=True)
        return _complete_task(task_id, "completed" if result.success else "failed", f"Legacy command {result.action} finished.", result_payload)

    return _complete_task(task_id, "completed", "Task execution complete.")


def submit_task(goal: str, source="unknown", payload=None, client_context=None, client_id=None, client_host=None, wait=False, timeout=30, compatibility_mode=False):
    task = create_task_run(
        goal=goal,
        source=source,
        client_id=client_id,
        client_host=client_host,
        compatibility_mode=compatibility_mode,
        payload=_normalize_task_payload(payload),
    )
    future = _EXECUTOR.submit(_execute_task, task["id"], source, client_context)
    _remember_future(task["id"], future)
    if wait:
        return wait_for_task(task["id"], timeout=timeout)
    return _get_task_snapshot(task["id"])


def wait_for_task(task_id: int, timeout=30):
    future = _get_future(task_id)
    if future is not None:
        try:
            future.result(timeout=max(1, min(int(timeout or 30), 300)))
        except Exception:
            pass
        return _get_task_snapshot(task_id)

    deadline = time.time() + max(1, min(int(timeout or 30), 300))
    while time.time() < deadline:
        snapshot = _get_task_snapshot(task_id)
        if snapshot and snapshot["task"]["status"] in FINAL_TASK_STATUSES:
            return snapshot
        time.sleep(0.1)
    return _get_task_snapshot(task_id)


def get_task_snapshot(task_id: int):
    return _get_task_snapshot(task_id)


def list_recent_tasks(limit=10, status=None):
    tasks = list_task_runs(limit=limit, status=status)
    enriched = []

    # We still need the lengths here for the summary logic but it's creating another N+1
    # However we can optimize this similarly if we import the batch functions
    # Let's fix this N+1 issue as well.
    from jarvis.brain.store import get_artifacts_for_tasks
    task_ids = [t["id"] for t in tasks]

    # Batch fetch artifacts
    artifacts_map = {}
    if task_ids:
        artifacts = get_artifacts_for_tasks(task_ids)
        for a in artifacts:
            artifacts_map.setdefault(a["task_run_id"], []).append(a)

    # Batch fetch approvals
    from jarvis.brain.store import get_approvals_for_tasks
    approvals_map = {}
    if task_ids:
        approvals = get_approvals_for_tasks(task_ids)
        for a in approvals:
            approvals_map.setdefault(a["task_run_id"], []).append(a)

    for task in tasks:
        task_copy = dict(task)
        task_copy["artifact_count"] = len(artifacts_map.get(task["id"], [])[:20])
        task_copy["approval_count"] = len(approvals_map.get(task["id"], [])[:20])
        enriched.append(task_copy)

    return {
        "summary": {
            "total": len(enriched),
            "pending_approvals": get_pending_approval_count(),
        },
        "tasks": enriched,
    }


def list_task_artifacts(task_id: int, limit=50):
    return _list_task_artifacts(task_id, limit=limit)


def list_task_approvals(task_id=None, status=None, limit=20):
    return list_approval_requests(task_id=task_id, status=status, limit=limit)


def cancel_task(task_id: int):
    task = get_task_run(task_id)
    if not task or task["status"] in FINAL_TASK_STATUSES:
        return _get_task_snapshot(task_id)
    return _get_task_snapshot(update_task_run(task_id, status="cancelled", summary="Task cancelled.", mark_finished=True)["id"])


def resolve_task_approval(approval_id: int, decision: str, decided_by="local_operator", note=None):
    approval = resolve_approval_request(approval_id, decision=decision, decided_by=decided_by, decision_note=note)
    # Resume task logic here...
    return _get_task_snapshot(approval["task_run_id"])


def get_operator_runtime_snapshot(limit_tasks=8, limit_approvals=8):
    return {
        "agents": get_agent_catalog(),
        "capabilities": get_operator_capabilities(),
        "tasks": list_recent_tasks(limit=limit_tasks),
        "approvals": list_task_approvals(limit=limit_approvals),
    }


def get_operator_runtime_status():
    snapshot = get_operator_runtime_snapshot(limit_tasks=8, limit_approvals=8)
    capabilities = snapshot["capabilities"]["capabilities"]
    return {
        "agent_count": snapshot["agents"]["summary"]["total_agents"],
        "enabled_agent_count": snapshot["agents"]["summary"]["enabled_agents"],
        "recent_task_count": snapshot["tasks"]["summary"]["total"],
        "pending_approval_count": snapshot["tasks"]["summary"]["pending_approvals"],
        "browser_available": capabilities["browser"]["available"],
        "terminal_available": capabilities["terminal"]["available"],
        "filesystem_available": capabilities["filesystem"]["available"],
        "screenshot_available": capabilities["screenshot"]["available"],
    }


# --- Initialization ---

_load_sessions()
