"""
==========================================================================
  JARVIS AGENTIC ENGINE — "The Thinking Loop"
  ────────────────────────────────────────────

  Inspired by Claude Code's QueryEngine.ts — this module gives Jarvis
  the ability to THINK through complex tasks step by step.

  HOW IT WORKS:
  ─────────────
  1. User says: "Build me a Python calculator"
  2. Jarvis sends the task to the AI (Gemma 4)
  3. AI plans the steps and generates code
  4. Jarvis executes each step using smart_tools
  5. Jarvis reports back what was built

  This is NOT a simple prompt-response. It's a multi-step reasoning
  engine that can chain tools together.
==========================================================================
"""

from __future__ import annotations

import json
import logging
import os
import re
import urllib.request

from jarvis.config import (
    OLLAMA_URL,
    GOOGLE_AI_API_KEY,
    GEMMA4_CLOUD_MODEL,
    AI_MODEL,
    PROJECTS_DIR,
)
from jarvis.ai.ollama_runtime import resolve_ollama_model

logger = logging.getLogger(__name__)


# ─────────────────────────────────────────────
#  AI THINK — Send a prompt, get text back
# ─────────────────────────────────────────────
def ai_think(prompt: str, max_tokens: int = 500) -> str:
    """
    Send a prompt to the AI and get a text response.

    Tries: Ollama (Gemma 4 local) → Gemma 4 Cloud → error message.

    This is the core reasoning primitive — all smart tools that need
    AI reasoning call this function.
    """
    # Try Ollama first
    result = _think_ollama(prompt, max_tokens)
    if result:
        return result

    # Try Gemma 4 Cloud
    if GOOGLE_AI_API_KEY:
        result = _think_google_ai(prompt, max_tokens)
        if result:
            return result

    return "Sorry Sir, I couldn't think right now. Both local and cloud AI are unavailable."


def _think_ollama(prompt: str, max_tokens: int = 500) -> str | None:
    """Think using local Ollama (Gemma 4)."""
    try:
        model_name, _, _ = resolve_ollama_model()
        payload = json.dumps({
            "model": model_name,
            "messages": [
                {"role": "system", "content": "You are JARVIS, an AI assistant. Be concise and helpful. When writing code, write clean, well-commented code."},
                {"role": "user", "content": prompt},
            ],
            "stream": False,
            "options": {
                "temperature": 0.7,
                "num_predict": max_tokens,
            },
        }).encode("utf-8")

        req = urllib.request.Request(
            f"{OLLAMA_URL}/api/chat",
            data=payload,
            headers={"Content-Type": "application/json"},
        )

        with urllib.request.urlopen(req, timeout=180) as resp:
            data = json.loads(resp.read().decode())

        content = data.get("message", {}).get("content", "").strip()
        if content:
            return content

    except Exception as e:
        logger.warning("Ollama think failed: %s", e)

    return None


_gemma_client_instance = None

def _think_google_ai(prompt: str, max_tokens: int = 500) -> str | None:
    """Think using Gemma 4 via Google AI Studio (free tier)."""
    try:
        global _gemma_client_instance
        from google import genai

        if _gemma_client_instance is None:
            # ⚡ Bolt: Lazy load Google AI client to eliminate ~75-90ms initialization latency per request
            _gemma_client_instance = genai.Client(api_key=GOOGLE_AI_API_KEY)

        response = _gemma_client_instance.models.generate_content(
            model=GEMMA4_CLOUD_MODEL,
            contents=prompt,
        )

        content = response.text.strip() if response.text else ""
        if content:
            return content

    except Exception as e:
        logger.warning("Google AI think failed: %s", e)

    return None


# ─────────────────────────────────────────────
#  BUILD TASK — Multi-step project builder
# ─────────────────────────────────────────────
_BUILD_PROMPT = """You are JARVIS project builder. The user wants you to build something.

TASK: {description}

You must respond with a JSON object containing the project plan:
{{
  "project_name": "short_name",
  "summary": "One sentence describing what was built",
  "steps": [
    "short implementation step",
    "short implementation step"
  ],
  "files": [
    {{
      "path": "relative/path/to/file.py",
      "purpose": "What this file is for",
      "content": "full file content here"
    }}
  ]
}}

RULES:
- Write complete, working code (not pseudocode)
- Include all necessary imports
- Add helpful comments
- Use proper file structure
- Make it runnable immediately
- Keep it simple but functional
- Output ONLY the JSON, nothing else
"""


def plan_build_task(description: str) -> dict | None:
    prompt = _BUILD_PROMPT.format(description=description)
    raw = ai_think(prompt, max_tokens=2000)
    if not raw or raw.startswith("Sorry"):
        return None

    return _parse_build_json(raw)


def execute_build_task_payload(description: str) -> dict:
    """
    Execute a structured build session using a plan-first loop.
    """
    from jarvis.tools.smart_tools import smart_file_write

    plan = plan_build_task(description)
    if not plan:
        return {
            "ok": False,
            "description": description,
            "summary": "Jarvis could not produce a valid build plan.",
            "project_name": None,
            "project_dir": None,
            "steps": [{"step": "plan", "status": "failed", "detail": "build_plan_unavailable"}],
            "files_created": [],
            "approvals_requested": [],
        }

    project_name = plan.get("project_name", "jarvis_project")
    summary = plan.get("summary", "Project built successfully.")
    steps = plan.get("steps", [])
    files = plan.get("files", [])
    project_dir = os.path.join(PROJECTS_DIR, project_name)
    session_payload = {
        "ok": True,
        "description": description,
        "project_name": project_name,
        "project_dir": project_dir,
        "summary": summary,
        "steps": [],
        "files_created": [],
        "approvals_requested": [],
    }

    if not files:
        session_payload["ok"] = False
        session_payload["steps"].append({"step": "plan", "status": "failed", "detail": "no_files_generated"})
        return session_payload

    session_payload["steps"].append(
        {
            "step": "plan",
            "status": "completed",
            "detail": f"Prepared {len(files)} file(s) for {project_name}.",
            "planner_steps": steps if isinstance(steps, list) else [],
        }
    )

    if isinstance(steps, list):
        for step_text in steps:
            clean_step = str(step_text or "").strip()
            if clean_step:
                session_payload["steps"].append({"step": clean_step, "status": "planned"})

    for file_info in files:
        fpath = file_info.get("path", "")
        content = file_info.get("content", "")
        if not fpath or not content:
            continue

        full_path = os.path.join(project_dir, fpath)
        result = smart_file_write(full_path, content)
        session_payload["files_created"].append(
            {
                "path": full_path,
                "relative_path": fpath,
                "purpose": str(file_info.get("purpose") or "").strip() or None,
                "result": result,
                "ok": result.startswith("✅"),
            }
        )
        session_payload["steps"].append(
            {
                "step": f"write:{fpath}",
                "status": "completed" if result.startswith("✅") else "failed",
                "detail": result,
            }
        )

    if not session_payload["files_created"]:
        session_payload["ok"] = False
        session_payload["steps"].append({"step": "write", "status": "failed", "detail": "no_valid_files_to_write"})

    return session_payload


def execute_build_task(description: str) -> str:
    payload = execute_build_task_payload(description)
    if not payload["ok"]:
        return (
            f"Couldn't complete the build session.\n"
            f"Summary: {payload['summary']}\n"
            f"Steps:\n" + "\n".join(f"  - {step['step']}: {step['status']}" for step in payload["steps"])
        )

    file_lines = [
        f"  {entry['result']}"
        for entry in payload["files_created"]
    ]
    return (
        f"🏗️ Project Built: {payload['project_name']}\n"
        f"   Location: {payload['project_dir']}\n"
        f"   Summary: {payload['summary']}\n"
        f"{'─' * 50}\n"
        f"Files created:\n" + "\n".join(file_lines)
    )


def _parse_build_json(text: str) -> dict | None:
    """Parse a JSON build plan from AI output (handles markdown wrapping)."""
    # Try direct parse
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass

    # Strip markdown code blocks
    cleaned = re.sub(r"^```(?:json)?\s*\n?", "", text.strip())
    cleaned = re.sub(r"\n?```$", "", cleaned.strip())
    try:
        return json.loads(cleaned)
    except json.JSONDecodeError:
        pass

    # Try to find JSON object in the text
    match = re.search(r"\{.*\"files\".*\}", text, re.DOTALL)
    if match:
        try:
            return json.loads(match.group())
        except json.JSONDecodeError:
            pass

    return None
