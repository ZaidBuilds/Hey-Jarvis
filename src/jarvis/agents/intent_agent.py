"""
Intent classification agent.
"""

from __future__ import annotations

from jarvis.ai.intent import classify_intent


def classify_request(user_input: str) -> dict:
    return classify_intent(user_input)


__all__ = ["classify_request"]
