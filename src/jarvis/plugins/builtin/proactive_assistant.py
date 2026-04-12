"""
Proactive assistant plugin for digests, next-step guidance, and routine plans.
"""

from __future__ import annotations

from jarvis.plugins.base import JarvisPlugin
from jarvis.services.proactivity import generate_daily_digest, get_proactive_snapshot, suggest_next_action
from jarvis.tools.automation import execute_workflow


class ProactiveAssistantPlugin(JarvisPlugin):
    """Context-aware digests and routine prompts."""

    def __init__(self):
        super().__init__(
            name="Proactive Assistant",
            keywords=[
                "daily digest", "what should i do next", "next step", "next move",
                "my day", "plan my day", "today overview", "today summary",
                "start work mode", "work mode", "prepare for meeting", "meeting prep",
                "close out day", "follow up", "focus mode", "priority check",
            ],
            description="Proactive guidance, routine startup, and next-step suggestions",
        )

    def execute(self, query):
        q = str(query or "").strip().lower()

        if any(token in q for token in ["daily digest", "priority check", "status digest", "my day", "plan my day", "today overview", "today summary"]):
            return generate_daily_digest()

        if any(token in q for token in ["what should i do next", "next step", "next move", "follow up"]):
            return suggest_next_action()

        if "focus mode" in q:
            snapshot = get_proactive_snapshot()
            if snapshot["priority_items"]:
                first = snapshot["priority_items"][0]
                return f"Focus mode recommendation: stay on {first['label']} until the {first['type']} for {first['when_label']} is clear."
            return "Focus mode recommendation: keep a single task in motion and avoid switching context until your next agenda item."

        if any(token in q for token in ["start work mode", "work mode"]):
            return execute_workflow("work mode")

        if any(token in q for token in ["prepare for meeting", "meeting prep"]):
            return execute_workflow("prepare for meeting")

        if "close out day" in q:
            return execute_workflow("close out day")

        return ""

