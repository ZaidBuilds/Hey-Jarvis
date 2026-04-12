"""
Chrome-focused browser plugin with simple rule-based commands.
"""

from __future__ import annotations

import re
import webbrowser
from urllib.parse import quote_plus

from jarvis.plugins.base import JarvisPlugin
from jarvis.tools.system_control import close_app, open_app


def _extract_search_query(query: str) -> str:
    patterns = [
        r"search chrome for[:\s]+(.+)",
        r"search in chrome for[:\s]+(.+)",
        r"open chrome and search[:\s]+(.+)",
        r"chrome search[:\s]+(.+)",
    ]
    for pattern in patterns:
        match = re.search(pattern, query, re.IGNORECASE)
        if match:
            return match.group(1).strip().rstrip(".")
    return ""


class ChromePlugin(JarvisPlugin):
    permissions = ("network", "process_control")
    risk_level = "medium"

    def __init__(self):
        super().__init__(
            name="Chrome Plugin",
            keywords=[
                "open chrome",
                "close chrome",
                "launch chrome",
                "chrome search",
                "search chrome for",
                "search in chrome for",
                "open chrome and search",
            ],
            description="Open, close, and search with Google Chrome",
        )

    def execute(self, query):
        q = " ".join(str(query or "").strip().split())
        q_lower = q.lower()

        search_term = _extract_search_query(q)
        if search_term:
            open_app("chrome")
            url = f"https://www.google.com/search?q={quote_plus(search_term)}"
            webbrowser.open(url)
            return f"Opened Chrome search for {search_term}."

        if any(token in q_lower for token in ["open chrome", "launch chrome", "start chrome"]):
            return open_app("chrome")

        if "close chrome" in q_lower:
            return close_app("chrome")

        return ""
