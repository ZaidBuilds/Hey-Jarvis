"""
Blocking question broker for runtime tasks.
"""

from __future__ import annotations

import threading
import uuid
from dataclasses import asdict, dataclass
from datetime import datetime

from jarvis.brain import update_session_metadata


def _now() -> str:
    return datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S")


@dataclass
class PendingQuestion:
    question_id: str
    task_id: int | None
    session_id: str | None
    prompt: str
    options: list[str]
    status: str = "pending"
    answer: str | None = None
    created_at: str = ""
    answered_at: str | None = None

    def as_dict(self) -> dict:
        return asdict(self)


class UserQuestionBroker:
    def __init__(self):
        self._lock = threading.RLock()
        self._questions: dict[str, PendingQuestion] = {}
        self._events: dict[str, threading.Event] = {}

    def ask(self, question: str, *, task_id: int | None = None, session_id: str | None = None, options=None) -> dict:
        item = PendingQuestion(
            question_id=f"q_{uuid.uuid4().hex[:10]}",
            task_id=task_id,
            session_id=session_id,
            prompt=str(question or "").strip(),
            options=[str(option).strip() for option in (options or []) if str(option).strip()],
            created_at=_now(),
        )
        with self._lock:
            self._questions[item.question_id] = item
            self._events[item.question_id] = threading.Event()
        if session_id:
            update_session_metadata(session_id, pending_question_id=item.question_id)
        try:
            from jarvis.brain.store import update_task_run

            if task_id is not None:
                update_task_run(task_id, status="awaiting_input", summary=item.prompt)
        except Exception:
            pass
        return item.as_dict()

    def answer(self, question_id: str, response: str) -> dict | None:
        with self._lock:
            item = self._questions.get(str(question_id or "").strip())
            if item is None:
                return None
            item.status = "answered"
            item.answer = str(response or "").strip()
            item.answered_at = _now()
            event = self._events.get(item.question_id)
            if event is not None:
                event.set()
        if item.session_id:
            update_session_metadata(item.session_id, pending_question_id=None)
        try:
            from jarvis.brain.store import update_task_run

            if item.task_id is not None:
                update_task_run(item.task_id, status="running", summary=f"Answered question: {item.prompt}")
        except Exception:
            pass
        return item.as_dict()

    def wait_for_answer(self, question_id: str, timeout: int = 60) -> str | None:
        event = self._events.get(str(question_id or "").strip())
        if event is None:
            return None
        event.wait(timeout=max(1, min(int(timeout or 60), 600)))
        item = self._questions.get(str(question_id or "").strip())
        return item.answer if item and item.status == "answered" else None

    def list_pending(self) -> list[dict]:
        with self._lock:
            return [item.as_dict() for item in self._questions.values() if item.status == "pending"]

    def get(self, question_id: str) -> dict | None:
        with self._lock:
            item = self._questions.get(str(question_id or "").strip())
            return item.as_dict() if item else None


question_broker = UserQuestionBroker()
