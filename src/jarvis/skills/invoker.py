"""
Invoke skills through the managed task runtime.
"""

from __future__ import annotations

from jarvis.brain import update_session_metadata
from jarvis.skills.loader import SkillDefinition, get_skill, list_skills


def build_skill_prompt(skill: SkillDefinition, args: str = "") -> str:
    prompt = skill.body.strip()
    if skill.when_to_use:
        prompt += f"\n\nWhen to use: {skill.when_to_use}"
    if skill.allowed_tools:
        prompt += "\nAllowed tools: " + ", ".join(skill.allowed_tools)
    if args:
        prompt += f"\n\nUser args: {args}"
    return prompt.strip()


def invoke_skill(skill_name: str, args: str = "", session_id: str | None = None, source: str = "skill", wait: bool = False):
    from jarvis.services.task_manager import create_task

    skill = get_skill(skill_name)
    if skill is None:
        return {"ok": False, "error": f"unknown_skill:{skill_name}", "skills": list_skills()}

    if session_id:
        session = update_session_metadata(session_id) or {}
        invoked = list(session.get("invoked_skills") or [])
        if skill.name not in invoked:
            invoked.append(skill.name)
        update_session_metadata(session_id, invoked_skills=invoked)

    task_type = "plan" if skill.requires_plan_mode else "skill"
    return create_task(
        goal=f"Skill {skill.name}: {args}".strip(),
        task_type=task_type,
        source=source,
        payload={
            "skill_name": skill.name,
            "skill_args": str(args or "").strip(),
            "skill_prompt": build_skill_prompt(skill, args=args),
            "skill_meta": skill.as_dict(),
        },
        session_id=session_id,
        wait=wait,
    )

