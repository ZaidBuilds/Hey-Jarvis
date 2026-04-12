"""
Proactive assistant logic built on planner state and lightweight workflow heuristics.
"""

from __future__ import annotations

from datetime import datetime, timedelta

from jarvis.services.planner import get_agenda, get_tasks, list_events, list_reminders


_last_follow_up = {"message": None, "at": None}


def _parse_timestamp(value):
    if not value:
        return None
    text = str(value).strip().replace("T", " ")
    try:
        return datetime.fromisoformat(text)
    except ValueError:
        try:
            return datetime.strptime(text[:19], "%Y-%m-%d %H:%M:%S")
        except ValueError:
            return None


def _period(now):
    hour = now.hour
    if 5 <= hour < 10:
        return "morning"
    if 10 <= hour < 17:
        return "workday"
    if 17 <= hour < 22:
        return "evening"
    return "night"


def _meeting_event(events):
    for event in events:
        title = str(event.get("title") or "").lower()
        if any(token in title for token in ["meeting", "call", "demo", "client", "interview"]):
            return event
    return None


def _build_priority_items(now, tasks, reminders, events):
    items = []

    for task in tasks:
        due_at = _parse_timestamp(task.get("due_at"))
        if due_at and due_at <= now:
            items.append(
                {
                    "type": "task",
                    "label": task["text"],
                    "when_at": task.get("due_at"),
                    "when_label": task.get("due_label") or "Overdue",
                    "urgency": "high",
                }
            )

    soon_cutoff = now + timedelta(hours=2)
    for reminder in reminders:
        remind_at = _parse_timestamp(reminder.get("remind_at"))
        if remind_at and remind_at <= soon_cutoff:
            items.append(
                {
                    "type": "reminder",
                    "label": reminder["task"],
                    "when_at": reminder.get("remind_at"),
                    "when_label": reminder.get("remind_label") or "Soon",
                    "urgency": "high" if remind_at <= now + timedelta(minutes=30) else "medium",
                }
            )

    event_cutoff = now + timedelta(hours=4)
    for event in events:
        starts_at = _parse_timestamp(event.get("starts_at"))
        if starts_at and starts_at <= event_cutoff:
            items.append(
                {
                    "type": "event",
                    "label": event["title"],
                    "when_at": event.get("starts_at"),
                    "when_label": event.get("starts_label") or "Today",
                    "urgency": "medium",
                }
            )

    items.sort(key=lambda item: (item["urgency"] != "high", item.get("when_at") or ""))
    return items[:5]


def _build_suggestions(now, period, tasks, reminders, events, priority_items):
    suggestions = []
    meeting = _meeting_event(events)

    if period in {"morning", "workday"}:
        suggestions.append(
            {
                "label": "Daily Digest",
                "command": "daily digest",
                "reason": "Review your schedule, reminders, and system status.",
            }
        )

    if tasks:
        suggestions.append(
            {
                "label": "What Next",
                "command": "what should i do next",
                "reason": f"{len(tasks)} open task{'s' if len(tasks) != 1 else ''} still need attention.",
            }
        )

    if period in {"morning", "workday"}:
        suggestions.append(
            {
                "label": "Work Mode",
                "command": "start work mode",
                "reason": "Launch into your current work routine and planner context.",
            }
        )

    if meeting:
        suggestions.append(
            {
                "label": "Meeting Prep",
                "command": "prepare for meeting",
                "reason": f"Upcoming meeting detected: {meeting['title']}.",
            }
        )

    if reminders:
        suggestions.append(
            {
                "label": "Review Reminders",
                "command": "show reminders",
                "reason": f"{len(reminders)} reminder{'s' if len(reminders) != 1 else ''} are pending.",
            }
        )

    if period in {"evening", "night"} and (tasks or priority_items):
        suggestions.append(
            {
                "label": "Close Out Day",
                "command": "close out day",
                "reason": "Summarize what remains and prepare tomorrow's agenda.",
            }
        )

    deduped = []
    seen = set()
    for suggestion in suggestions:
        key = suggestion["command"]
        if key in seen:
            continue
        seen.add(key)
        deduped.append(suggestion)
    return deduped[:4]


def get_proactive_snapshot():
    now = datetime.now()
    tasks = get_tasks(include_completed=False, limit=8)
    reminders = list_reminders(status="pending", limit=6)
    events = list_events(limit=6, days=2)
    period = _period(now)
    priority_items = _build_priority_items(now, tasks, reminders, events)
    suggestions = _build_suggestions(now, period, tasks, reminders, events, priority_items)
    agenda = get_agenda(limit=5)

    if priority_items:
        headline = f"Priority: {priority_items[0]['label']}"
    elif tasks:
        headline = f"Focus on: {tasks[0]['text']}"
    elif agenda:
        headline = f"Next up: {agenda[0]['label']}"
    else:
        headline = "Your queue is clear right now."

    summary_parts = []
    if tasks:
        summary_parts.append(f"{len(tasks)} open task{'s' if len(tasks) != 1 else ''}")
    if reminders:
        summary_parts.append(f"{len(reminders)} reminder{'s' if len(reminders) != 1 else ''}")
    if events:
        summary_parts.append(f"{len(events)} scheduled event{'s' if len(events) != 1 else ''}")
    summary = ", ".join(summary_parts) if summary_parts else "No urgent planner items."

    return {
        "period": period,
        "headline": headline,
        "summary": summary,
        "priority_items": priority_items,
        "suggestions": suggestions,
        "agenda_preview": agenda,
        "generated_at": now.strftime("%Y-%m-%d %H:%M:%S"),
    }


def generate_daily_digest():
    snapshot = get_proactive_snapshot()
    headline = snapshot["headline"]
    summary = snapshot["summary"]
    if snapshot["priority_items"]:
        first = snapshot["priority_items"][0]
        return f"{headline}. {summary}. Top priority is {first['label']} scheduled for {first['when_label']}."
    if snapshot["agenda_preview"]:
        first = snapshot["agenda_preview"][0]
        return f"{headline}. {summary}. Your next scheduled item is {first['label']} at {first['when_label']}."
    return f"{headline} {summary}"


def suggest_next_action():
    snapshot = get_proactive_snapshot()
    if snapshot["priority_items"]:
        first = snapshot["priority_items"][0]
        return f"Your next move should be {first['label']}. It is flagged as {first['urgency']} priority for {first['when_label']}."
    if snapshot["suggestions"]:
        first = snapshot["suggestions"][0]
        return f"I recommend {first['label'].lower()}. {first['reason']}"
    return "You are clear right now, Sir. No urgent follow-up is needed."


def get_workflow_plan(workflow_name):
    name = str(workflow_name or "").strip().lower()
    snapshot = get_proactive_snapshot()
    events = list_events(limit=6, days=2)
    meeting = _meeting_event(events)

    if name in {"work", "work mode", "start work mode", "code", "coding mode"}:
        steps = [
            "Review your top pending task.",
            "Check the next agenda item or reminder.",
            "Open your main work apps and continue execution.",
        ]
        return {
            "workflow_key": "work_mode",
            "headline": "Work mode is ready.",
            "summary": snapshot["headline"],
            "steps": steps,
            "launch_apps": ["code", "chrome"],
        }

    if name in {"prepare for meeting", "meeting prep", "client meeting", "prepare client meeting"}:
        label = meeting["title"] if meeting else "your next scheduled conversation"
        steps = [
            "Review the relevant note or task context.",
            "Confirm the time window and any pending follow-up items.",
            "Open your meeting tools only if you are ready to switch context.",
        ]
        return {
            "workflow_key": "meeting_prep",
            "headline": f"Meeting prep ready for {label}.",
            "summary": snapshot["summary"],
            "steps": steps,
            "launch_apps": ["chrome"] if meeting else [],
        }

    if name in {"close out day", "shutdown routine", "end work", "wrap up"}:
        steps = [
            "Review anything still open in your task list.",
            "Capture a final note if something should roll into tomorrow.",
            "Check tomorrow's next agenda item before you stop.",
        ]
        return {
            "workflow_key": "close_out_day",
            "headline": "Close-out routine ready.",
            "summary": snapshot["summary"],
            "steps": steps,
            "launch_apps": [],
        }

    return None


def get_follow_up_prompt(cooldown_minutes=30):
    snapshot = get_proactive_snapshot()
    if not snapshot["priority_items"]:
        return None

    first = snapshot["priority_items"][0]
    if first["urgency"] != "high":
        return None

    message = f"Sir, follow up on {first['label']}. It is scheduled for {first['when_label']}."
    now = datetime.now()
    last_message = _last_follow_up["message"]
    last_at = _last_follow_up["at"]
    if last_message == message and last_at and now - last_at < timedelta(minutes=cooldown_minutes):
        return None

    _last_follow_up["message"] = message
    _last_follow_up["at"] = now
    return message

