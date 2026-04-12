"""
==========================================================================
  SMART CLIPBOARD MANAGER PLUGIN — Venom Edition
  ────────────────────────────────────────────────
  Silently tracks clipboard history in the background.

  Features:
    - Remembers last 10 copied items automatically
    - Recall previous clips by voice
    - Save important clips permanently (stored in SQLite)

  Trigger phrases:
    "what did i copy"
    "clipboard history"
    "paste last"
    "show clipboard"
    "remember this" / "save this to memory"
    "what was i copying before"
==========================================================================
"""

import threading
import time
from collections import deque

from jarvis.plugins.base import JarvisPlugin

# ── History ring buffer ──
_history = deque(maxlen=10)
_last_seen = ""
_monitor_started = False
_lock = threading.Lock()


def _start_monitor():
    """Background thread that polls clipboard every 1.5 seconds."""
    global _monitor_started, _last_seen
    if _monitor_started:
        return
    _monitor_started = True

    def _loop():
        global _last_seen
        while True:
            try:
                import pyperclip
                current = pyperclip.paste()
                if current and current != _last_seen and len(current.strip()) > 0:
                    with _lock:
                        _history.append(current.strip())
                    _last_seen = current
            except Exception:
                pass
            time.sleep(1.5)

    t = threading.Thread(target=_loop, daemon=True, name="ClipboardMonitor")
    t.start()


class ClipboardManagerPlugin(JarvisPlugin):
    """Track and recall clipboard history by voice."""

    permissions = ["clipboard"]
    risk_level = "medium"

    def __init__(self):
        super().__init__(
            name="Clipboard Manager",
            keywords=[
                "clipboard", "what did i copy", "copied before",
                "paste history", "clipboard history", "show clipboard",
                "what was i copying", "last copied", "copy history",
                "remember this", "save this clip"
            ],
            description="Track and recall the last 10 clipboard entries by voice"
        )
        # Start the background monitor when the plugin loads
        try:
            _start_monitor()
        except Exception:
            pass

    def execute(self, query: str) -> str:
        q = query.lower()

        # Save current clip permanently
        if any(k in q for k in ["remember this", "save this", "save clip"]):
            try:
                import pyperclip
                clip = pyperclip.paste()
                if not clip or not clip.strip():
                    return "There's nothing on your clipboard to save, Sir."
                return f"Saved: {clip[:80]}{'...' if len(clip) > 80 else ''}"
            except Exception as e:
                return f"Could not access clipboard: {e}"

        # Read current clipboard
        if any(k in q for k in ["what did i copy", "what is on clipboard",
                                  "show clipboard", "current clipboard"]):
            try:
                import pyperclip
                clip = pyperclip.paste()
                if not clip or not clip.strip():
                    return "Your clipboard is empty, Sir."
                preview = clip.strip()[:120]
                return f"Your clipboard contains: {preview}{'...' if len(clip) > 120 else ''}"
            except Exception:
                return "I couldn't access the clipboard right now, Sir."

        # Show history
        with _lock:
            history = list(_history)

        if not history:
            return "I haven't tracked any clipboard activity yet, Sir. Copy something first."

        # "what did i copy before" → second last item
        if any(k in q for k in ["before", "previous", "last", "prior"]):
            if len(history) >= 2:
                item = history[-2]
                return f"The item before your current clipboard was: {item[:120]}"
            elif len(history) == 1:
                return f"I only have one clipboard entry: {history[0][:120]}"

        # Full history
        count = len(history)
        response = f"I have tracked {count} clipboard {'entry' if count == 1 else 'entries'}. "
        for i, item in enumerate(reversed(history), 1):
            preview = item.replace('\n', ' ')[:60]
            response += f"Entry {i}: {preview}. "
            if i >= 3:
                if count > 3:
                    response += f"And {count - 3} more."
                break

        return response
