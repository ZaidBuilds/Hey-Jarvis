"""
Frontend package helpers.
"""

from __future__ import annotations

from pathlib import Path


def get_frontend_dir() -> Path:
    return Path(__file__).resolve().parents[3] / "frontend"


__all__ = ["get_frontend_dir"]
