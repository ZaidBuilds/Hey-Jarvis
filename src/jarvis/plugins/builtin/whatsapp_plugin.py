"""
WhatsApp helper plugin for messaging and launching the desktop/web client.
"""

from __future__ import annotations

import re
import webbrowser

from jarvis.ai.features import findContact, whatsApp
from jarvis.plugins.base import JarvisPlugin
from jarvis.tools.system_control import open_app


class WhatsAppPlugin(JarvisPlugin):
    permissions = ("network", "process_control", "desktop_automation")
    risk_level = "medium"

    def __init__(self):
        super().__init__(
            name="WhatsApp Plugin",
            keywords=[
                "open whatsapp",
                "launch whatsapp",
                "send whatsapp",
                "send message to",
                "whatsapp message",
            ],
            description="Open WhatsApp and send message flows using saved contacts",
        )

    def execute(self, query):
        q = " ".join(str(query or "").strip().split())
        q_lower = q.lower()

        if any(token in q_lower for token in ["open whatsapp", "launch whatsapp", "start whatsapp"]):
            app_result = open_app("whatsapp")
            if "don't know how to open whatsapp" in app_result.lower():
                webbrowser.open("https://web.whatsapp.com/")
                return "Opened WhatsApp Web in your browser."
            return app_result

        patterns = [
            r"send whatsapp(?: message)? to (.+?) saying (.+)",
            r"send message to (.+?) saying (.+)",
            r"whatsapp message (.+?) saying (.+)",
        ]
        for pattern in patterns:
            match = re.search(pattern, q, re.IGNORECASE)
            if not match:
                continue
            contact_name = match.group(1).strip().rstrip(".")
            message_text = match.group(2).strip().rstrip(".")
            mobile_no, resolved_name = findContact(contact_name)
            if not mobile_no:
                return f"I could not find a saved contact for {contact_name}, Sir."
            whatsApp(mobile_no, message_text, "message", resolved_name or contact_name)
            return f"Preparing a WhatsApp message for {resolved_name or contact_name}."

        return ""
