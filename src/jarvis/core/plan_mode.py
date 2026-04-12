"""
Plan mode coordinator and plan task generation.
"""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field

from jarvis.ai.agentic_engine import ai_think
from jarvis.brain import update_session_metadata


@dataclass
class PlanDraft:
    title: str
    summary: str
    steps: list[str] = field(default_factory=list)
    suggested_tools: list[str] = field(default_factory=list)
    risks: list[str] = field(default_factory=list)
    assumptions: list[str] = field(default_factory=list)
    success_criteria: list[str] = field(default_factory=list)
    open_questions: list[str] = field(default_factory=list)

    def as_dict(self) -> dict:
        return asdict(self)


_PLAN_PROMPT = """You are the Jarvis planning runtime.

Task: {goal}

Return ONLY JSON in this format:
{{
  "title": "short plan title",
  "summary": "1-2 sentence summary",
  "steps": ["step 1", "step 2"],
  "suggested_tools": ["tool_name"],
  "risks": ["risk"],
  "assumptions": ["assumption"],
  "success_criteria": ["criterion"],
  "open_questions": ["question"]
}}
"""


def enter_plan_mode(session_id: str) -> dict | None:
    return update_session_metadata(session_id, previous_mode="default", mode="plan")


def exit_plan_mode(session_id: str) -> dict | None:
    return update_session_metadata(session_id, previous_mode="plan", mode="default", needs_plan_exit_notice=True)


def generate_plan_draft(goal: str) -> PlanDraft:
    raw = ai_think(_PLAN_PROMPT.format(goal=str(goal or "").strip()), max_tokens=1200)
    try:
        if raw.strip().startswith("```"):
            raw = raw.strip().strip("`")
            raw = raw.split("\n", 1)[-1]
        payload = json.loads(raw)
        return PlanDraft(
            title=str(payload.get("title") or "Execution plan").strip() or "Execution plan",
            summary=str(payload.get("summary") or "").strip() or "Plan generated.",
            steps=[str(item).strip() for item in payload.get("steps", []) if str(item).strip()],
            suggested_tools=[str(item).strip() for item in payload.get("suggested_tools", []) if str(item).strip()],
            risks=[str(item).strip() for item in payload.get("risks", []) if str(item).strip()],
            assumptions=[str(item).strip() for item in payload.get("assumptions", []) if str(item).strip()],
            success_criteria=[str(item).strip() for item in payload.get("success_criteria", []) if str(item).strip()],
            open_questions=[str(item).strip() for item in payload.get("open_questions", []) if str(item).strip()],
        )
    except Exception:
        lines = [str(item).strip("- ").strip() for item in raw.splitlines() if str(item).strip()]
        title = lines[0] if lines else "Execution plan"
        return PlanDraft(
            title=title,
            summary=raw[:240].strip() or "Plan generated.",
            steps=lines[:8],
            suggested_tools=[],
            risks=[],
            assumptions=[],
            success_criteria=[],
            open_questions=[],
        )

