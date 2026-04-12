"""
Simple recurring task scheduler backed by managed tasks.
"""

from __future__ import annotations

import json
import os
import threading
import time
import uuid
from datetime import datetime
from jarvis.services.paths import get_runtime_state_dir


_SCHEDULER_PATH = os.path.join(get_runtime_state_dir(), "scheduler.json")
_LOCK = threading.RLock()
_JOBS: dict[str, dict] = {}
_THREADS: dict[str, threading.Thread] = {}


def _now() -> str:
    return datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S")


def _save_jobs() -> None:
    os.makedirs(os.path.dirname(_SCHEDULER_PATH), exist_ok=True)
    with open(_SCHEDULER_PATH, "w", encoding="utf-8") as handle:
        json.dump({"jobs": list(_JOBS.values())}, handle, indent=2, ensure_ascii=True)


def _load_jobs() -> None:
    if not os.path.exists(_SCHEDULER_PATH):
        return
    try:
        with open(_SCHEDULER_PATH, "r", encoding="utf-8") as handle:
            payload = json.load(handle)
    except (OSError, ValueError):
        return
    for item in payload.get("jobs", []) if isinstance(payload, dict) else []:
        if isinstance(item, dict) and item.get("job_id"):
            _JOBS[item["job_id"]] = item


def _runner(job_id: str) -> None:
    while True:
        with _LOCK:
            job = dict(_JOBS.get(job_id) or {})
        if not job or job.get("status") != "scheduled":
            return
        interval = max(1, min(int(job.get("interval_seconds") or 60), 86400))
        time.sleep(interval)
        with _LOCK:
            current = dict(_JOBS.get(job_id) or {})
        if not current or current.get("status") != "scheduled":
            return
        try:
            from jarvis.services.task_manager import create_task
            from jarvis.skills.invoker import invoke_skill

            if current.get("skill_name"):
                invoke_skill(current["skill_name"], args=current.get("prompt", ""), session_id=current.get("session_id"), source="scheduler", wait=False)
            else:
                create_task(
                    current.get("prompt") or "Scheduled job",
                    task_type=current.get("task_type") or "schedule",
                    source="scheduler",
                    payload=current.get("payload") if isinstance(current.get("payload"), dict) else {},
                    session_id=current.get("session_id"),
                    wait=False,
                )
            with _LOCK:
                if job_id in _JOBS:
                    _JOBS[job_id]["last_run_at"] = _now()
                    if not _JOBS[job_id].get("recurring", True):
                        _JOBS[job_id]["status"] = "completed"
                    _save_jobs()
        except Exception as exc:
            with _LOCK:
                if job_id in _JOBS:
                    _JOBS[job_id]["last_error"] = str(exc)
                    _JOBS[job_id]["status"] = "failed"
                    _save_jobs()
            return


def schedule_job(prompt: str, interval_seconds: int, *, recurring: bool = True, session_id: str | None = None, task_type: str = "schedule", skill_name: str | None = None, payload=None) -> dict:
    job = {
        "job_id": f"job_{uuid.uuid4().hex[:10]}",
        "prompt": str(prompt or "").strip(),
        "interval_seconds": max(1, min(int(interval_seconds or 60), 86400)),
        "recurring": bool(recurring),
        "session_id": session_id,
        "task_type": str(task_type or "schedule").strip() or "schedule",
        "skill_name": str(skill_name or "").strip() or None,
        "payload": dict(payload or {}),
        "status": "scheduled",
        "created_at": _now(),
        "last_run_at": None,
        "last_error": None,
    }
    with _LOCK:
        _JOBS[job["job_id"]] = job
        _save_jobs()
        thread = threading.Thread(target=_runner, args=(job["job_id"],), daemon=True, name=f"scheduler_{job['job_id']}")
        _THREADS[job["job_id"]] = thread
        thread.start()
    return dict(job)


def cancel_job(job_id: str) -> dict | None:
    with _LOCK:
        job = _JOBS.get(str(job_id or "").strip())
        if job is None:
            return None
        job["status"] = "cancelled"
        _save_jobs()
        return dict(job)


def list_jobs() -> dict:
    with _LOCK:
        jobs = sorted(_JOBS.values(), key=lambda item: item.get("created_at", ""), reverse=True)
        return {"summary": {"total_jobs": len(jobs), "active_jobs": len([item for item in jobs if item.get("status") == "scheduled"])}, "jobs": [dict(item) for item in jobs]}


_load_jobs()

