"""
==========================================================================
  CODE ASSISTANT PLUGIN — Venom Edition
  ───────────────────────────────────────
  Routes code-related queries to Ollama with a specialized system prompt
  that makes llama3.2:3b act as a focused coding assistant.

  The response is returned with ```code``` markers so the frontend can
  render it with syntax highlighting.

  Trigger phrases:
    "write a python function to..."
    "write code for..."
    "write a script that..."
    "how do i code..."
    "generate code for..."
    "debug this code: ..."
    "explain this code: ..."
    "what does this code do: ..."
    "fix this: ..."
    "write html/css/js/sql for..."
==========================================================================
"""

import json
import urllib.request
from jarvis.plugins.base import JarvisPlugin
from jarvis.config import OLLAMA_URL
from jarvis.ai.ollama_runtime import resolve_ollama_model

CODE_SYSTEM_PROMPT = """You are an expert coding assistant integrated into the Venom AI system.
Your job is to write clean, efficient, well-commented code.

Rules:
- Always wrap code in triple backticks with the language name (e.g. ```python)
- Keep explanations SHORT (2-3 sentences max before/after code)
- Prefer simple, readable solutions
- Add helpful comments inside the code
- If asked to debug, identify the bug and show the fixed version
- Speak in a direct, confident tone — you are Venom's technical mind
"""


def _ask_ollama_code(user_message: str) -> str:
    """Send to Ollama with the code-specialized system prompt."""
    model_name, _, _ = resolve_ollama_model()
    payload = json.dumps({
        "model": model_name,
        "messages": [
            {"role": "system", "content": CODE_SYSTEM_PROMPT},
            {"role": "user",   "content": user_message}
        ],
        "stream": False,
        "options": {
            "temperature": 0.3,   # Lower = more deterministic code
            "num_predict": 600
        }
    }).encode("utf-8")

    req = urllib.request.Request(
        f"{OLLAMA_URL}/api/chat",
        data=payload,
        headers={"Content-Type": "application/json"}
    )

    with urllib.request.urlopen(req, timeout=90) as r:
        result = json.loads(r.read().decode("utf-8"))

    return result.get("message", {}).get("content", "").strip()


class CodeAssistantPlugin(JarvisPlugin):
    """Route code questions to Ollama with a specialized coding system prompt."""

    def __init__(self):
        super().__init__(
            name="Code Assistant",
            keywords=[
                # Write/generate code
                "write a python", "write python", "write a script",
                "write a function", "write code", "generate code",
                "write html", "write css", "write javascript", "write js",
                "write sql", "write a class", "write an algorithm",
                "create a function", "create a script", "make a function",
                # Debug / explain
                "debug this", "fix this code", "fix this bug",
                "explain this code", "what does this code do",
                "why is this code", "help with code",
                # How to code
                "how do i code", "how to code", "how to write",
                "how do i write a", "code for", "script to",
                # Language-specific
                "in python", "in javascript", "in java", "in c++",
                "with sql", "with html",
            ],
            description="AI-powered code generation and debugging via Ollama"
        )

    def execute(self, query: str) -> str:
        try:
            print(f"[CODE ASSISTANT] Querying Ollama for: {query[:80]}")
            response = _ask_ollama_code(query)

            if not response:
                return "I couldn't generate code for that. Try being more specific, Sir."

            # If no code block was returned, wrap in a note
            if "```" not in response:
                response = f"Here's what I have for you:\n\n{response}"

            return response

        except Exception as e:
            return f"Code assistant is unavailable right now, Sir. Error: {str(e)[:80]}"
