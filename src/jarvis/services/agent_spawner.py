"""
In-process agent and team orchestration.
"""

from __future__ import annotations

import threading
import uuid
from concurrent.futures import ThreadPoolExecutor


_EXECUTOR = ThreadPoolExecutor(max_workers=4)
_LOCK = threading.RLock()
_TEAMS: dict[str, dict] = {}


def spawn_agent(task: str, *, context: str = "", session_id: str | None = None, parent_task_id: str | None = None):
    from jarvis.services.task_manager import create_task

    future = _EXECUTOR.submit(
        create_task,
        str(task or "").strip(),
        task_type="agent",
        source="agent_spawner",
        payload={"context": str(context or "").strip(), "parent_task_id": parent_task_id},
        session_id=session_id,
        wait=False,
    )
    return future.result()


def create_team(name: str, members: list[str] | None = None) -> dict:
    team = {
        "team_id": f"team_{uuid.uuid4().hex[:10]}",
        "name": str(name or "").strip() or "team",
        "members": [str(item).strip() for item in (members or []) if str(item).strip()],
    }
    with _LOCK:
        _TEAMS[team["team_id"]] = team
    return dict(team)


def delete_team(team_id: str) -> dict | None:
    with _LOCK:
        team = _TEAMS.pop(str(team_id or "").strip(), None)
        return dict(team) if team else None


def send_message(target: str, message: str) -> dict:
    return {"ok": True, "target": str(target or "").strip(), "message": str(message or "").strip()}


def list_teams() -> list[dict]:
    with _LOCK:
        return [dict(item) for item in _TEAMS.values()]

