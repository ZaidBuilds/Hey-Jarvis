"""
Model router for selecting the best backend.
"""

from __future__ import annotations

from jarvis.config import AI_MODEL, GEMINI_API_KEY, GROQ_API_KEY


def select_model(task_type="general", prefer_local=False) -> dict:
    task_type = str(task_type or "general").strip().lower()

    if prefer_local:
        return {"backend": "ollama", "reason": "local_preference"}

    if task_type in {"simple_command", "tool"}:
        return {"backend": "rule_based", "reason": "fast_path"}

    if task_type in {"complex_reasoning", "planning"}:
        if GROQ_API_KEY:
            return {"backend": "groq", "reason": "cloud_reasoning"}
        if GEMINI_API_KEY:
            return {"backend": "gemini", "reason": "cloud_fallback"}
        return {"backend": "ollama", "reason": "local_fallback"}

    return {"backend": AI_MODEL, "reason": "configured_default"}


__all__ = ["select_model"]
