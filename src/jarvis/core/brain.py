"""
High-level brain facade for LLM chat and command routing.
"""

from __future__ import annotations

from jarvis.ai.features import ai_respond
from jarvis.ai.intent import classify_intent
from jarvis.ai.streaming import stream_ai_response
from jarvis.core.command import process_command


def route_command(message, source="brain", emit_ui=True, audit_context=None, client_context=None):
    """Route a user message through Jarvis's command pipeline."""
    return process_command(
        message=message,
        source=source,
        emit_ui=emit_ui,
        audit_context=audit_context,
        client_context=client_context,
    )


def classify(message: str):
    """Classify a user message into a structured action."""
    return classify_intent(message)


def respond(message: str, stream=True):
    """Send a message to the LLM layer."""
    if stream:
        response = stream_ai_response(message)
        if response:
            return response
    return ai_respond(message)
