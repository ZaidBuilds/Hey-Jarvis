"""
==========================================================================
  SMART DAILY BRIEFING PLUGIN — Venom Edition
  ─────────────────────────────────────────────
  One command → full morning intelligence report:
    1. Time & date
    2. Live weather (from WeatherPlugin)
    3. Top 3 news headlines (from NewsPlugin)
    4. Battery & system status
    5. Any pending tasks (if task system is present)

  Trigger phrases:
    "briefing", "morning briefing", "daily briefing"
    "give me my briefing", "what's the plan", "status report"
    "good morning jarvis", "good morning venom"
==========================================================================
"""

try:
    import psutil
except ImportError:
    psutil = None
from datetime import datetime
from jarvis.plugins.base import JarvisPlugin


def _get_time_greeting():
    hour = datetime.now().hour
    if 5 <= hour < 12:
        return "Good morning"
    elif 12 <= hour < 17:
        return "Good afternoon"
    elif 17 <= hour < 21:
        return "Good evening"
    else:
        return "Good night"


def _get_weather_snippet():
    try:
        from jarvis.plugins.builtin.weather import WeatherPlugin, DEFAULT_CITY
        wp = WeatherPlugin()
        result = wp.execute(f"weather in {DEFAULT_CITY}")
        # Trim to first sentence only for the briefing
        return result.split(".")[0] + "." if result else ""
    except Exception:
        return ""


def _get_news_snippet():
    try:
        from jarvis.plugins.builtin.news import _fetch_headlines
        headlines = _fetch_headlines(count=3)
        if not headlines:
            return ""
        news = "Top 3 headlines: "
        for i, h in enumerate(headlines, 1):
            news += f"{i}. {h}. "
        return news
    except Exception:
        return ""


def _get_system_snippet():
    if psutil is None:
        return ""
    try:
        cpu = int(psutil.cpu_percent(interval=0.5))
        ram = int(psutil.virtual_memory().percent)
        parts = [f"CPU is at {cpu}%", f"RAM at {ram}%"]

        battery = psutil.sensors_battery()
        if battery:
            status = "charging" if battery.power_plugged else "on battery"
            parts.append(f"battery at {int(battery.percent)}% and {status}")

        return "System status: " + ", ".join(parts) + "."
    except Exception:
        return ""


def _get_tasks_snippet():
    try:
        from jarvis.services.planner import get_planner_snapshot

        snapshot = get_planner_snapshot(task_limit=3, reminder_limit=2, note_limit=1, agenda_limit=3)
        task_count = int((snapshot.get("tasks") or {}).get("pending_count") or 0)
        reminder_count = int((snapshot.get("reminders") or {}).get("pending_count") or 0)

        parts = []
        if task_count == 0:
            parts.append("You have no pending tasks.")
        else:
            parts.append(f"You have {task_count} pending task{'s' if task_count > 1 else ''}.")

        if reminder_count > 0:
            parts.append(f"There {'is' if reminder_count == 1 else 'are'} {reminder_count} active reminder{'s' if reminder_count != 1 else ''}.")
        return " ".join(parts)
    except Exception:
        return ""


class BriefingPlugin(JarvisPlugin):
    """Full smart morning briefing — weather + news + system + tasks."""

    permissions = ["network"]

    def __init__(self):
        super().__init__(
            name="Daily Briefing",
            keywords=[
                "briefing", "daily briefing", "morning briefing",
                "give me my briefing", "status report", "what's the plan",
                "good morning jarvis", "good morning venom",
                "morning report", "intel report", "daily report"
            ],
            description="Comprehensive daily briefing: time, weather, news, system status"
        )

    def execute(self, query: str) -> str:
        greeting = _get_time_greeting()
        now = datetime.now()
        date_str = now.strftime("%A, %B %d")
        time_str = now.strftime("%I:%M %p")

        parts = [
            f"{greeting}, Sir. Today is {date_str} and the time is {time_str}.",
        ]

        weather = _get_weather_snippet()
        if weather:
            parts.append(weather)

        system = _get_system_snippet()
        if system:
            parts.append(system)

        tasks = _get_tasks_snippet()
        if tasks:
            parts.append(tasks)

        news = _get_news_snippet()
        if news:
            parts.append("Here are your top headlines. " + news)

        parts.append("We are ready. What shall we do today?")

        return " ".join(parts)

