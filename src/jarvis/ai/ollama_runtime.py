"""
Helpers for resolving the active local Ollama model.

Gemma 4 is the preferred model family:
  - gemma4       — 31B dense, best reasoning (needs 16GB+ VRAM)
  - gemma4:e4b   — 4B, great for laptops
  - gemma4:e2b   — 2B, ultra-light, runs anywhere
"""

from __future__ import annotations

import glob
import json
import os
import urllib.request
from pathlib import Path

from jarvis.config import OLLAMA_URL, OLLAMA_MODEL


# ── Preferred model order ──
# Gemma 4 variants first, then other solid open-source models as fallbacks.
MODEL_PREFERENCE = [
    # Because system only has 8GB RAM, prioritize the 1.6GB 2b model!
    "gemma2:2b",
    "gemma2",
    "gemma:2b",
    "gemma4",
    "gemma4:e4b",
    "qwen2.5-coder:3b",
]


def _ordered_unique_models(models: list[str]) -> list[str]:
    preferred = []
    remainder = []
    seen = set()

    for model in models:
        name = str(model or "").strip()
        if not name or name in seen:
            continue
        seen.add(name)
        if name in MODEL_PREFERENCE:
            preferred.append(name)
        else:
            remainder.append(name)

    preferred.sort(key=MODEL_PREFERENCE.index)
    remainder.sort()
    return preferred + remainder


def _candidate_manifest_roots() -> list[Path]:
    roots = []
    seen = set()

    candidates = [
        Path.home() / ".ollama" / "models" / "manifests",
    ]

    userprofile = os.getenv("USERPROFILE")
    if userprofile:
        candidates.append(Path(userprofile) / ".ollama" / "models" / "manifests")

    for path in glob.glob("/mnt/c/Users/*/.ollama/models/manifests"):
        candidates.append(Path(path))

    for candidate in candidates:
        if candidate.exists():
            key = str(candidate.resolve())
            if key not in seen:
                seen.add(key)
                roots.append(candidate)

    return roots


def detect_models_from_filesystem() -> list[str]:
    models = set()
    for root in _candidate_manifest_roots():
        for manifest in root.glob("registry.ollama.ai/library/*/*"):
            if manifest.is_file():
                model_name = manifest.parent.name
                tag = manifest.name
                models.add(f"{model_name}:{tag}")
    return sorted(models)


def detect_models_from_api(timeout: int = 2) -> list[str]:
    req = urllib.request.urlopen(f"{OLLAMA_URL}/api/tags", timeout=timeout)
    data = json.loads(req.read().decode())
    return sorted(m.get("name") for m in data.get("models", []) if m.get("name"))


def get_configured_ollama_model() -> str:
    return os.getenv("JARVIS_OLLAMA_MODEL", OLLAMA_MODEL).strip() or "gemma4"


def get_available_ollama_models() -> tuple[str, list[str]]:
    api_models = []
    filesystem_models = []
    api_source = False

    try:
        api_models = detect_models_from_api()
        api_source = True
    except Exception:
        api_models = []

    try:
        filesystem_models = detect_models_from_filesystem()
    except Exception:
        filesystem_models = []

    models = _ordered_unique_models(api_models + filesystem_models)
    if api_source:
        return "api", models
    if models:
        return "filesystem", models
    return "config", []


def resolve_ollama_model(preferred: str | None = None) -> tuple[str, str, list[str]]:
    preferred = (preferred or get_configured_ollama_model() or "").strip()
    source, models = get_available_ollama_models()

    if not models:
        return preferred or "gemma4", "config", []

    if preferred and preferred in models:
        return preferred, source, models

    for candidate in MODEL_PREFERENCE:
        if candidate in models:
            return candidate, source, models

    return models[0], source, models
