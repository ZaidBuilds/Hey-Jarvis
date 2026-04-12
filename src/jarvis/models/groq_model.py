"""
Groq backend facade.
"""

from __future__ import annotations

from jarvis.ai.features import _respond_groq
from jarvis.config import GROQ_API_KEY, GROQ_MODEL


def generate(prompt: str):
    return _respond_groq(prompt)


def status() -> dict:
    return {
        "backend": "groq",
        "configured_model": GROQ_MODEL,
        "available": bool(GROQ_API_KEY),
    }


__all__ = ["generate", "status"]
