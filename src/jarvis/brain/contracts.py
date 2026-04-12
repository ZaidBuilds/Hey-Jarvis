"""
Contracts for realtime voice/session runtime state.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any


@dataclass
class ToolInvocationResult:
    tool_name: str
    success: bool
    message: str | None = None
    error: str | None = None
    approval_required: bool = False
    approval_state: str = "not_required"
    artifact_refs: list[dict[str, Any]] = field(default_factory=list)

    def as_dict(self) -> dict[str, Any]:
        payload = asdict(self)
        payload["artifact_refs"] = [dict(item) for item in self.artifact_refs]
        return payload


@dataclass
class TurnContext:
    turn_id: str
    session_id: str
    source: str
    transcript: str = ""
    intent: str | None = None
    tool_calls: list[dict[str, Any]] = field(default_factory=list)
    response_state: str = "pending"
    response_text: str = ""
    task_id: int | None = None
    approval_state: str = "not_required"
    error: str | None = None
    started_at: str = ""
    updated_at: str = ""
    finished_at: str | None = None

    def as_dict(self) -> dict[str, Any]:
        payload = asdict(self)
        payload["tool_calls"] = [dict(item) for item in self.tool_calls]
        return payload


@dataclass
class VoiceSession:
    session_id: str
    client_id: str
    source: str
    state: str = "idle"
    mode: str = "default"
    previous_mode: str | None = None
    parent_session_id: str | None = None
    active_turn_id: str | None = None
    active_task_id: int | None = None
    active_plan_task_id: str | None = None
    last_plan_task_id: str | None = None
    pending_question_id: str | None = None
    last_intent: str | None = None
    last_transcript: str = ""
    last_response_text: str = ""
    last_error: str | None = None
    title: str = ""
    summary: str = ""
    needs_plan_exit_notice: bool = False
    budget: dict[str, Any] = field(default_factory=dict)
    invoked_skills: list[str] = field(default_factory=list)
    turn_count: int = 0
    interrupted_count: int = 0
    created_at: str = ""
    updated_at: str = ""

    def as_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class AssistantEvent:
    event_id: str
    type: str
    session_id: str
    turn_id: str | None = None
    payload: dict[str, Any] = field(default_factory=dict)
    ts: str = ""

    def as_dict(self) -> dict[str, Any]:
        return asdict(self)
