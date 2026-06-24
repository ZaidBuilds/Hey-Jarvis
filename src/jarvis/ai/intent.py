"""
==========================================================================
  JARVIS INTENT CLASSIFIER — Powered by Gemma 4
  ─────────────────────────────────────────────────────

  Uses Google Gemma 4 (local or cloud) to classify natural language
  into structured actions. This is the same technique behind Alexa, Siri,
  and Google Assistant.

  CLASSIFICATION CHAIN:
  ─────────────────────
  1. Try Gemma 4 via Ollama (local, fast, free)
  2. Try Gemma 4 via Google AI Studio (cloud, free tier)
  3. Default to "chat" if both fail

  SMART TOOLS (NEW):
  ──────────────────
  The classifier now understands complex agentic tasks:
  - "build me a calculator" → smart_build
  - "read the config file" → smart_read_file
  - "search for Python tutorials" → smart_web_search
  - "write code for a web scraper" → smart_write_code
  - "run pip install requests" → smart_run_command
==========================================================================
"""

import json
import urllib.request
import urllib.error
import re
from jarvis.config import OLLAMA_URL, GOOGLE_AI_API_KEY, AI_MODEL
from jarvis.ai.ollama_runtime import resolve_ollama_model


# ═══════════════════════════════════════════════
#  THE INTENT SYSTEM PROMPT
# ═══════════════════════════════════════════════

INTENT_PROMPT = """You are JARVIS intent classifier. Given a voice command, output ONLY a JSON object with the action.

ACTIONS:
volume_up|volume_down|volume_mute|volume_unmute
set_volume PARAMS:{"level":<0-100>}
brightness_up|brightness_down
set_brightness PARAMS:{"level":<0-100>}
take_screenshot|battery_status|system_info|cpu_usage|ram_usage
close_app PARAMS:{"app_name":"<name>"}
open_app PARAMS:{"app_name":"<name>"}
list_running_apps
open_folder PARAMS:{"folder_name":"<name>"}
list_recent_downloads
create_folder PARAMS:{"name":"<name>"}
minimize_all|close_window|switch_window|maximize_window
lock_screen|shutdown|restart|sleep
current_time|current_date
calculate PARAMS:{"expression":"<expr>"}
search_google PARAMS:{"query":"<q>"}
search_youtube PARAMS:{"query":"<q>"}
ip_address|clear_memory|daily_briefing
summarize_clipboard
set_reminder PARAMS:{"minutes":<int>,"task":"<desc>"}
execute_workflow PARAMS:{"workflow_name":"<name>"}
smart_file_search PARAMS:{"filename":"<name>"}
close_running_app PARAMS:{"app_name":"<name>"}
save_quick_note PARAMS:{"note_text":"<text>"}
read_text_from_screen
continuous_listening_on|continuous_listening_off
vision_scan — look around, what do you see, scan room, use camera
security_mode — watch room, guard, monitor for intruders
stop_security — stop/disable security
capture_snapshot — take a photo/picture
register_face — learn/register my face

SMART TOOLS (complex, agentic tasks):
smart_build PARAMS:{"description":"<what to build>"} — build, create, make something (app, project, tool)
smart_read_file PARAMS:{"file_path":"<path>"} — read a file and explain it
smart_write_code PARAMS:{"task":"<what to code>","language":"<lang>"} — write code for a task
smart_web_search PARAMS:{"query":"<search query>"} — search the web and summarize (Deep Research)
smart_web_fetch PARAMS:{"url":"<url>"} — fetch a URL and summarize
smart_browser_agent PARAMS:{"query":"<topic>"} — deeply research a topic by analyzing multiple websites
save_memory PARAMS:{"category":"user|project|facts","content":"<text>","title":"<short_desc>"} — remember a fact, preference, or project detail forever
query_memory PARAMS:{"query":"<search_term>"} — search long-term memory for a fact or detail
smart_run_command PARAMS:{"command":"<cmd>"} — run a terminal/shell command
smart_grep PARAMS:{"pattern":"<regex>","path":"<dir>"} — search code/files with regex
smart_find_files PARAMS:{"pattern":"<glob>"} — find files matching a pattern
smart_todo PARAMS:{"action":"add|list|done|remove","text":"<task>"} — manage todo list
smart_summarize PARAMS:{"text":"<text or topic>"} — summarize text or a topic

chat — general conversation, questions, NOT a system command

FORMAT: {"action":"<name>","params":{},"mood":"<mood>"}
Only output JSON. No explanation. If it's a question/conversation, use "chat".

Examples:
"make it dimmer" -> {"action":"brightness_down","params":{},"mood":"neutral"}
"I can barely hear" -> {"action":"volume_up","params":{},"mood":"urgent"}
"close chrome" -> {"action":"close_app","params":{"app_name":"chrome"},"mood":"neutral"}
"build me a python calculator" -> {"action":"smart_build","params":{"description":"python calculator"},"mood":"excited"}
"search for latest AI news" -> {"action":"smart_web_search","params":{"query":"latest AI news"},"mood":"curious"}
"read the config file" -> {"action":"smart_read_file","params":{"file_path":"config.py"},"mood":"neutral"}
"write code for a web scraper" -> {"action":"smart_write_code","params":{"task":"web scraper","language":"Python"},"mood":"neutral"}
"run pip install requests" -> {"action":"smart_run_command","params":{"command":"pip install requests"},"mood":"neutral"}
"who is Elon Musk" -> {"action":"chat","params":{},"mood":"curious"}
"""



# ═══════════════════════════════════════════════
#  CLASSIFY INTENT
# ═══════════════════════════════════════════════
def classify_intent(user_query):
    """
    Send the user's query to AI and get back a structured intent.

    Returns:
        dict: {"action": "...", "params": {...}} or None if failed

    Chain: Gemma 4 Ollama → Gemma 4 Cloud → default to chat
    """
    print(f"🧠 AI Intent Classification: '{user_query}'")

    # Try Ollama first (local Gemma 4)
    result = _classify_ollama(user_query)
    if result:
        return result

    # Try Google AI Studio (cloud Gemma 4)
    if GOOGLE_AI_API_KEY:
        result = _classify_google_ai(user_query)
        if result:
            return result

    # If all AI fails, return "chat" as default
    print("⚠️ Intent classification failed, defaulting to chat")
    return {"action": "chat", "params": {}}


def _classify_ollama(query):
    """Classify intent using local Ollama model (Gemma 4)."""
    try:
        model_name, _, _ = resolve_ollama_model()
        payload = json.dumps({
            "model": model_name,
            "messages": [
                {"role": "system", "content": INTENT_PROMPT},
                {"role": "user", "content": query}
            ],
            "stream": False,
            "options": {
                "temperature": 0.1,      # Low temp = more deterministic
                "num_predict": 150,       # Short response (just JSON)
            }
        }).encode('utf-8')

        req = urllib.request.Request(
            f"{OLLAMA_URL}/api/chat",
            data=payload,
            headers={"Content-Type": "application/json"},
            method="POST"
        )

        with urllib.request.urlopen(req, timeout=60) as response:
            data = json.loads(response.read().decode())
            content = data.get("message", {}).get("content", "").strip()
            print(f"🧠 AI Raw Response: {content}")
            return _parse_intent_json(content)

    except Exception as e:
        print(f"⚠️ Ollama intent classification failed: {e}")
        return None


_gemma_client_instance = None

def _classify_google_ai(query):
    """Classify intent using Google AI Studio (Gemma 4 cloud, free tier)."""
    try:
        global _gemma_client_instance
        from google import genai

        if _gemma_client_instance is None:
            # ⚡ Bolt: Lazy load Google AI client to eliminate ~75-90ms initialization latency per request
            _gemma_client_instance = genai.Client(api_key=GOOGLE_AI_API_KEY)

        from jarvis.config import GEMMA4_CLOUD_MODEL

        response = _gemma_client_instance.models.generate_content(
            model=GEMMA4_CLOUD_MODEL,
            contents=f"{INTENT_PROMPT}\n\nUser command: {query}",
        )

        content = response.text.strip()
        print(f"🧠 Gemma 4 Cloud Raw Response: {content}")
        return _parse_intent_json(content)

    except Exception as e:
        print(f"⚠️ Google AI intent classification failed: {e}")
        return None


def _parse_intent_json(text):
    """
    Parse the AI's response and extract the JSON intent.

    Handles extra text around JSON that models sometimes add.
    """
    if not text:
        return None

    # Try direct JSON parse first
    try:
        result = json.loads(text)
        if "action" in result:
            return result
    except json.JSONDecodeError:
        pass

    # Try to find JSON in the text using regex
    json_match = re.search(r'\{[^{}]*"action"[^{}]*\}', text, re.DOTALL)
    if json_match:
        try:
            result = json.loads(json_match.group())
            if "action" in result:
                return result
        except json.JSONDecodeError:
            pass

    # Try with nested braces (for params)
    json_match = re.search(r'\{.*"action".*\}', text, re.DOTALL)
    if json_match:
        try:
            result = json.loads(json_match.group())
            if "action" in result:
                return result
        except json.JSONDecodeError:
            pass

    print(f"⚠️ Could not parse intent JSON from: {text}")
    return None


# ═══════════════════════════════════════════════
#  TEST
# ═══════════════════════════════════════════════
if __name__ == "__main__":
    print("🧪 Testing Intent Classification with Gemma 4...\n")

    test_queries = [
        "make the screen less bright",
        "I can barely hear anything",
        "close chrome",
        "build me a python calculator",
        "search for latest AI news",
        "read the config file and explain it",
        "write code for a web scraper",
        "run pip install numpy",
        "find all python files in my project",
        "add to my todo list: finish the report",
        "tell me about artificial intelligence",
    ]

    for q in test_queries:
        print(f"  User: '{q}'")
        intent = classify_intent(q)
        print(f"  →  {intent}")
        print()

    print("✅ Intent classification test complete!")
