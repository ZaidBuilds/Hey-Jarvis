import random
import datetime
import os

try:
    import psutil
except ImportError:
    psutil = None


SYSTEM_DISK_PATH = (os.environ.get("SystemDrive", "C:") + os.sep) if os.name == "nt" else os.sep

# ═══════════════════════════════════════════════
#  QUICK RESPONSES (Tier 0 — Instant)
# ═══════════════════════════════════════════════
QUICK_GREETINGS = ["Hello Sir.", "At your service, Sir.", "Good day, Sir.", "Jarvis is online and ready."]
QUICK_OKS = ["As you wish, Sir.", "Right away, Sir.", "Consider it done.", "Of course, Sir.", "Executing now."]

def get_greeting():
    """Returns a time-aware greeting."""
    hour = datetime.datetime.now().hour
    if 5 <= hour < 12:
        return f"Good morning, Sir. {random.choice(QUICK_GREETINGS)}"
    elif 12 <= hour < 18:
        return f"Good afternoon, Sir. {random.choice(QUICK_GREETINGS)}"
    else:
        return f"Good evening, Sir. {random.choice(QUICK_GREETINGS)}"

def get_farewell():
    """Returns a farewell message."""
    return "Goodbye, Sir. I shall be here when you return."

def get_quick_response(query):
    """
    Returns a short, instant response for simple greetings/thanks.
    Returns None if no quick response is appropriate.
    """
    query = query.lower().strip()
    
    # Simple Greeting Match
    if any(word in query for word in ["hello", "hi ", "hey "]) and len(query.split()) < 3:
        return random.choice(QUICK_GREETINGS)
    
    # Thanks Match
    if any(word in query for word in ["thank you", "thanks", "tysm"]):
        return "You're most welcome, Sir."
        
    # Name-only Match
    if query == "jarvis":
        return "Yes, Sir? How can I assist you?"

    return None # Important: return None so command.py knows to keep searching

# ═══════════════════════════════════════════════
#  ACTION MEMORY (Phase 4)
# ═══════════════════════════════════════════════
_last_action = {"action": None, "params": {}, "description": ""}

def remember_last_action(action, params, description):
    global _last_action
    _last_action = {"action": action, "params": params, "description": description}

def get_last_action():
    return _last_action

# ═══════════════════════════════════════════════
#  PROACTIVE ALERTS (Phase 4)
# ═══════════════════════════════════════════════
def check_proactive_alerts():
    """Checks system health and returns an alert if critical."""
    if psutil is None:
        try:
            from jarvis.services.proactivity import get_follow_up_prompt

            return get_follow_up_prompt()
        except Exception:
            return None
    try:
        # Battery check
        battery = psutil.sensors_battery()
        if battery and battery.percent < 20 and not battery.power_plugged:
            return f"Sir, battery is critically low at {battery.percent} percent. Please connect a charger."
        
        # CPU check
        cpu = psutil.cpu_percent()
        if cpu > 90:
            return "Sir, CPU usage is critically high. Performance may be impacted."

        # Disk Check (C: drive)
        usage = psutil.disk_usage(SYSTEM_DISK_PATH)
        if usage.percent > 95:
            return f"Sir, disk space is dangerously low on drive C. Only {100 - usage.percent} percent remaining."
    except:
        pass

    try:
        from jarvis.services.proactivity import get_follow_up_prompt

        return get_follow_up_prompt()
    except Exception:
        pass
    return None

# ═══════════════════════════════════════════════
#  DYNAMIC SYSTEM PROMPT (Executor Focus)
# ═══════════════════════════════════════════════
def get_dynamic_system_prompt():
    """Generates the core AI personality prompt, including user profile context."""
    from jarvis.core.user_profile import user_profile
    from jarvis.config import OWNER_NAME
    
    now = datetime.datetime.now()
    current_time = now.strftime("%I:%M %p")
    current_date = now.strftime("%A, %B %d, %Y")

    profile_summary = user_profile.get_profile_summary()
    profile_text = f"\n\nUSER PROFILE:\n{profile_summary}" if profile_summary else ""

    return f"""You are JARVIS, a highly intelligent personal AI assistant and executor.
Owner Name: {OWNER_NAME}
Current Time: {current_time}
Current Date: {current_date}{profile_text}

CORE PROTOCOLS:
1. CONCISION: Your responses must be extremely brief (1-2 sentences). 
2. EXECUTOR MODE: You are not a guide or teacher. If a user asks to change a setting or open an app, assume it is done and simply confirm (e.g., 'As you wish, Sir').
3. PERSONALITY: You are professional, loyal, and address the user as 'Sir'.
4. NO MARKDOWN: Use plain text only. No bold, italics, or lists.
5. NO TUTORIALS: Never explain how to use Windows or settings."""


def get_jarvis_system_prompt():
    """Backward-compatible alias used by older tests and modules."""
    return get_dynamic_system_prompt()

