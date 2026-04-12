"""
Facade over persistent memory plus working notes, permanent memory, and file-state cache.
"""

from __future__ import annotations

import json
import os
from dataclasses import asdict, dataclass, field

from jarvis.core.persistent_memory import persistent_memory
from jarvis.services.paths import get_jarvis_user_home


_JARVIS_HOME = get_jarvis_user_home()
_MEMORY_DIR = os.path.join(_JARVIS_HOME, "memory")
_AUTO_MEMORY_PATH = os.path.join(_MEMORY_DIR, "auto.json")
_PERMANENT_MEMORY_PATH = os.path.join(_MEMORY_DIR, "permanent.md")
_FILE_STATE_PATH = os.path.join(_MEMORY_DIR, "file_state.json")


@dataclass
class BudgetLedger:
    prompt_tokens: int = 0
    completion_tokens: int = 0
    tool_calls: int = 0
    estimated_usd: float = 0.0
    limit_usd: float = 0.0
    limit_hit: bool = False

    def as_dict(self) -> dict:
        return asdict(self)


class FileStateCache:
    def __init__(self):
        self._cache = self._load()

    def _load(self) -> dict:
        try:
            with open(_FILE_STATE_PATH, "r", encoding="utf-8") as handle:
                return json.load(handle)
        except (FileNotFoundError, json.JSONDecodeError):
            return {}

    def _save(self) -> None:
        os.makedirs(_MEMORY_DIR, exist_ok=True)
        with open(_FILE_STATE_PATH, "w", encoding="utf-8") as handle:
            json.dump(self._cache, handle, indent=2, ensure_ascii=True)

    def remember(self, path: str) -> dict | None:
        target = os.path.abspath(os.path.expanduser(path))
        if not os.path.exists(target):
            return None
        stat = os.stat(target)
        payload = {"path": target, "mtime": stat.st_mtime, "size": stat.st_size}
        self._cache[target] = payload
        self._save()
        return payload

    def is_stale(self, path: str) -> bool:
        target = os.path.abspath(os.path.expanduser(path))
        entry = self._cache.get(target)
        if entry is None or not os.path.exists(target):
            return True
        stat = os.stat(target)
        return entry.get("mtime") != stat.st_mtime or entry.get("size") != stat.st_size

    def snapshot(self) -> list[dict]:
        return list(self._cache.values())


class MemoryEngine:
    def __init__(self):
        os.makedirs(_MEMORY_DIR, exist_ok=True)
        self.file_state_cache = FileStateCache()

    def add_user_message(self, content: str, intent=None, mood=None):
        return persistent_memory.add_user_message(content, intent=intent, mood=mood)

    def add_assistant_message(self, content: str):
        return persistent_memory.add_assistant_message(content)

    def get_context_window(self, max_messages: int = 20):
        messages = persistent_memory.get_messages()
        return messages[-max(1, min(int(max_messages or 20), 100)) :]

    def search_messages(self, query: str, limit: int = 10):
        return persistent_memory.search_messages(query, limit=limit)

    def get_summary(self):
        return persistent_memory.get_summary()

    def save_working_note(self, text: str, category: str = "general") -> dict:
        notes = self._load_json(_AUTO_MEMORY_PATH, default={"notes": []})
        item = {"text": str(text or "").strip(), "category": str(category or "general").strip() or "general"}
        notes["notes"].append(item)
        self._save_json(_AUTO_MEMORY_PATH, notes)
        return item

    def get_working_notes(self) -> list[dict]:
        return self._load_json(_AUTO_MEMORY_PATH, default={"notes": []}).get("notes", [])

    def remember_permanent(self, text: str) -> str:
        existing = self.read_permanent_memory()
        payload = (existing + "\n" + str(text or "").strip()).strip()
        with open(_PERMANENT_MEMORY_PATH, "w", encoding="utf-8") as handle:
            handle.write(payload + ("\n" if payload else ""))
        return payload

    def read_permanent_memory(self) -> str:
        try:
            with open(_PERMANENT_MEMORY_PATH, "r", encoding="utf-8") as handle:
                return handle.read().strip()
        except FileNotFoundError:
            return ""

    def compact(self, summary: str) -> dict:
        payload = self._load_json(_AUTO_MEMORY_PATH, default={"notes": []})
        payload["compaction_summary"] = str(summary or "").strip()
        self._save_json(_AUTO_MEMORY_PATH, payload)
        return payload

    def _load_json(self, path: str, default):
        try:
            with open(path, "r", encoding="utf-8") as handle:
                return json.load(handle)
        except (FileNotFoundError, json.JSONDecodeError):
            return default

    def _save_json(self, path: str, payload) -> None:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as handle:
            json.dump(payload, handle, indent=2, ensure_ascii=True)


memory_engine = MemoryEngine()

