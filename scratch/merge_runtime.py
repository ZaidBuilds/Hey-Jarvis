import os

# Paths
REALTIME_PATH = r"d:\zaidsystem\02_Coding\Projects\Jarvis\scratch\realtime_runtime.py"
OPERATOR_PATH = r"d:\zaidsystem\02_Coding\Projects\Jarvis\scratch\operator_runtime.py"
OUTPUT_PATH = r"d:\zaidsystem\02_Coding\Projects\Jarvis\src\jarvis\brain\runtime.py"

def merge():
    # Read Realtime (Voice)
    with open(REALTIME_PATH, "r", encoding="utf-16le") as f:
        realtime_lines = f.readlines()
    
    # Read Operator (Tasks)
    with open(OPERATOR_PATH, "r", encoding="utf-16le") as f:
        operator_lines = f.readlines()

    # Create merged file
    # We'll take headers and common imports from both
    
    merged = []
    merged.append('"""\n')
    merged.append('JARVIS Unified Brain Runtime\n')
    merged.append('────────────────────────────\n')
    merged.append('Consolidated runtime for Sessions, Voice, and Task Execution.\n')
    merged.append('"""\n\n')
    
    merged.append('from __future__ import annotations\n')
    merged.append('import json\n')
    merged.append('import os\n')
    merged.append('import threading\n')
    merged.append('import uuid\n')
    merged.append('import time\n')
    merged.append('from datetime import datetime\n')
    merged.append('from concurrent.futures import ThreadPoolExecutor\n\n')
    
    merged.append('from jarvis.core import state as legacy_state\n')
    merged.append('from jarvis.brain.contracts import AssistantEvent, ToolInvocationResult, TurnContext, VoiceSession\n')
    merged.append('from jarvis.brain.store import (\n')
    merged.append('    create_approval_request, create_task_artifact, create_task_run, create_task_step,\n')
    merged.append('    get_approval_request, get_task_run, get_task_snapshot as _get_task_snapshot,\n')
    merged.append('    list_approval_requests, list_task_artifacts as _list_task_artifacts, list_task_runs,\n')
    merged.append('    resolve_approval_request, update_task_run, update_task_step,\n')
    merged.append('    get_pending_approval_count, get_agent_catalog\n')
    merged.append(')\n')
    merged.append('from .capabilities import get_operator_capabilities\n\n')
    
    # Global state
    merged.append('# --- Global Runtime State ---\n')
    merged.append('_LOCK = threading.RLock()\n')
    merged.append('_THREAD_CONTEXT = threading.local()\n')
    merged.append('_SESSIONS: dict[str, VoiceSession] = {}\n')
    merged.append('_SESSION_KEYS: dict[str, str] = {}\n')
    merged.append('_TURNS: dict[str, TurnContext] = {}\n')
    merged.append('_EVENTS: list[AssistantEvent] = []\n')
    merged.append('_FUTURES = {}\n')
    merged.append('_EXECUTOR = ThreadPoolExecutor(max_workers=4, thread_name_prefix="BrainTask")\n')
    merged.append('FINAL_TASK_STATUSES = {"completed", "failed", "cancelled", "killed"}\n\n')
    
    # Helper functions
    merged.append('# --- Helpers ---\n')
    merged.append('def _now() -> str:\n')
    merged.append('    return datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S")\n\n')
    
    merged.append('def _new_id(prefix: str) -> str:\n')
    merged.append('    return f"{prefix}_{uuid.uuid4().hex[:10]}"\n\n')
    
    merged.append('def _normalize_text(value, fallback: str) -> str:\n')
    merged.append('    return str(value or "").strip() or fallback\n\n')
    
    # Realtime functions (add them all from scratch/realtime_runtime.py via some pattern or just manually)
    # Since I can't easily parse them here, I'll just write a script that concatenates them carefully.
    
    # I'll just use the content I see in the files.
    
    with open(OUTPUT_PATH, "w", encoding="utf-8") as f:
        f.writelines(merged)
        
        # Append all functions from Realtime that don't conflict
        # ... actually I'll just do it manually with multi_replace_file_content or similar.
    
if __name__ == "__main__":
    # merge()
    pass
