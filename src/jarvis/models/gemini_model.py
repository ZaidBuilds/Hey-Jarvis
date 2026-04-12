"""
Gemini backend facade.
"""

from __future__ import annotations

from jarvis.ai.features import _respond_gemini
from jarvis.config import GEMINI_API_KEY, LLM_KEY


def generate(prompt: str):
    return _respond_gemini(prompt)


def status() -> dict:
    return {
        "backend": "gemini",
        "configured_model": "gemini-2.0-flash",
        "available": bool(GEMINI_API_KEY or LLM_KEY),
    }


__all__ = ["generate", "status"]
