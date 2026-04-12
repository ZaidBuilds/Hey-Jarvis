"""
Ollama backend facade.
"""

from __future__ import annotations

from jarvis.ai.features import _respond_ollama
from jarvis.ai.ollama_runtime import get_available_ollama_models, resolve_ollama_model


def generate(prompt: str):
    return _respond_ollama(prompt)


def status() -> dict:
    resolved, source, available = resolve_ollama_model()
    detected_source, detected = get_available_ollama_models()
    return {
        "backend": "ollama",
        "resolved_model": resolved,
        "resolution_source": source,
        "detected_source": detected_source,
        "available_models": available or detected,
    }


__all__ = ["generate", "status"]
