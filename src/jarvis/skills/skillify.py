"""
Generate reusable skills from session context.
"""

from __future__ import annotations

import os
import re

from jarvis.ai.agentic_engine import ai_think
from jarvis.core.memory_engine import memory_engine
from jarvis.services.paths import get_jarvis_user_home


_USER_SKILLS_DIR = os.path.join(get_jarvis_user_home(), "skills")


def _safe_slug(value: str) -> str:
    slug = re.sub(r"[^a-zA-Z0-9_-]+", "-", str(value or "").strip().lower()).strip("-")
    return slug or "new-skill"


def generate_skill_from_session(name: str, session_id: str | None = None, description: str = "") -> dict:
    history = memory_engine.get_context_window(12)
    prompt = (
        "Convert this conversation history into a reusable SKILL.md file with YAML frontmatter.\n"
        "Return valid markdown only.\n\n"
        f"Skill name: {name}\n"
        f"Description: {description}\n"
        f"Session id: {session_id or 'current'}\n"
        f"History:\n{history}\n"
    )
    generated = ai_think(prompt, max_tokens=1600)
    slug = _safe_slug(name)
    target_dir = os.path.join(_USER_SKILLS_DIR, slug)
    os.makedirs(target_dir, exist_ok=True)
    target_path = os.path.join(target_dir, "SKILL.md")
    with open(target_path, "w", encoding="utf-8") as handle:
        handle.write(generated.strip() + "\n")
    return {"ok": True, "name": slug, "path": target_path, "content": generated.strip()}

