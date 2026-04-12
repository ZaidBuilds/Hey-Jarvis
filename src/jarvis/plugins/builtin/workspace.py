import logging
import webbrowser
from jarvis.plugins.base import JarvisPlugin

logger = logging.getLogger(__name__)

class WorkspacePlugin(JarvisPlugin):
    """
    Workspace integration for Google & Productivity tools.
    Current version: Web-Redirect Mode (supports Gmail, Calendar, Drive).
    Future version: Direct API integration.
    """
    
    def __init__(self):
        super().__init__(
            name="Workspace Agent",
            keywords=["gmail", "calendar", "google drive", "docs", "meeting", "email"],
            description="Manage your Google Workspace and productivity apps"
        )
        self.mappings = {
            "gmail": "https://mail.google.com",
            "calendar": "https://calendar.google.com",
            "drive": "https://drive.google.com",
            "docs": "https://docs.google.com",
            "meet": "https://meet.google.com",
        }

    def execute(self, query: str) -> str:
        query = query.lower()
        
        # 1. Direct App Opening
        for key, url in self.mappings.items():
            if key in query:
                webbrowser.open(url)
                return f"Opening your Google {key.capitalize()}, Sir."

        # 2. Search specific intents
        if "email" in query or "mail" in query:
            if "search" in query or "find" in query:
                search_term = query.split("search")[-1].strip()
                url = f"https://mail.google.com/mail/u/0/#search/{search_term.replace(' ', '+')}"
                webbrowser.open(url)
                return f"Searching your Gmail for '{search_term}', Sir."
            webbrowser.open(self.mappings["gmail"])
            return "Launching your Gmail, Sir."

        if "meeting" in query or "schedule" in query:
            webbrowser.open(self.mappings["calendar"])
            return "Opening your calendar so you can check your schedule, Sir."

        return "I can help you with Gmail, Calendar, and Drive. What would you like to do, Sir?"
