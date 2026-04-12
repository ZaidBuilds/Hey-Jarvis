"""
Unified organizer plugin for notes, reminders, agenda items, and contact lookup.
"""

from __future__ import annotations

import re
from datetime import datetime, timedelta

from jarvis.plugins.base import JarvisPlugin
from jarvis.services.planner import (
    cancel_reminder,
    create_event,
    create_note,
    create_reminder,
    find_contacts,
    get_agenda,
    get_planner_snapshot,
    get_recent_notes,
    list_contacts,
    list_reminders,
    search_notes,
)
from jarvis.utils.eel_compat import eel


def _refresh_ui():
    try:
        eel.updatePlannerPanel(get_planner_snapshot())
    except Exception:
        pass


def _parse_clock(time_phrase, base_date):
    text = " ".join(str(time_phrase or "").strip().lower().split()).removeprefix("at ").strip()
    if not text:
        return datetime.combine(base_date, datetime.min.time()).replace(hour=9, minute=0)

    match = re.fullmatch(r"(\d{1,2})(?::(\d{2}))?\s*(am|pm)?", text)
    if not match:
        return None

    hour = int(match.group(1))
    minute = int(match.group(2) or 0)
    meridiem = match.group(3)

    if meridiem:
        if hour == 12:
            hour = 0
        if meridiem == "pm":
            hour += 12
    elif hour < 8:
        hour += 12

    return datetime.combine(base_date, datetime.min.time()).replace(hour=hour, minute=minute)


def _parse_relative_day(day_word):
    now = datetime.now()
    word = str(day_word or "").strip().lower()
    if word == "tomorrow":
        return (now + timedelta(days=1)).date()
    return now.date()


def _format_note_list(notes):
    if not notes:
        return "You do not have any saved notes yet, Sir."
    parts = []
    for index, note in enumerate(notes[:3], 1):
        parts.append(f"{index}. {note['text']}")
    return "Here are your latest notes. " + " ".join(parts)


def _format_reminder_list(reminders):
    if not reminders:
        return "You have no pending reminders right now, Sir."
    parts = []
    for reminder in reminders[:4]:
        label = reminder.get("remind_label") or reminder.get("remind_at") or "unknown time"
        parts.append(f"#{reminder['id']} {reminder['task']} at {label}.")
    return "Upcoming reminders. " + " ".join(parts)


def _format_agenda(items):
    if not items:
        return "Your agenda is clear for the next two days, Sir."
    parts = []
    for item in items[:5]:
        label = item.get("when_label") or item.get("when_at") or "unscheduled"
        kind = item.get("item_type", "item")
        parts.append(f"{kind.capitalize()}: {item['label']} at {label}.")
    return "Here is your agenda. " + " ".join(parts)


def _format_contacts(matches):
    if not matches:
        return "I could not find a matching contact, Sir."
    parts = []
    for contact in matches[:3]:
        detail = contact.get("mobile_no") or contact.get("email") or "no contact details saved"
        parts.append(f"{contact['name']} - {detail}.")
    return "Contact lookup results. " + " ".join(parts)


class OrganizerPlugin(JarvisPlugin):
    """Notes, reminders, agenda, and contact lookups."""

    def __init__(self):
        super().__init__(
            name="Organizer",
            keywords=[
                "note that", "add note", "save note", "quick note", "remember that", "remember ",
                "capture this", "recent notes", "show notes",
                "remind me in", "remind me at", "remind me tomorrow", "my reminders", "show reminders",
                "cancel reminder", "agenda", "my schedule", "today's plan", "schedule ",
                "add event", "create event", "find contact", "show contact", "list contacts",
            ],
            description="Organizer workflows for notes, reminders, agenda, and contact lookup",
        )

    def execute(self, query):
        q = " ".join(query.strip().split())
        q_lower = q.lower()

        note_patterns = [
            r"(?:take|save|add|write) (?:a )?note[:\s]+(.+)",
            r"note that[:\s]+(.+)",
            r"quick note[:\s]+(.+)",
            r"remember that[:\s]+(.+)",
            r"remember[:\s]+(.+)",
            r"capture this[:\s]+(.+)",
        ]
        for pattern in note_patterns:
            match = re.search(pattern, q_lower)
            if match:
                note_text = q[match.start(1):].strip().rstrip(".")
                create_note(note_text, source="plugin_organizer")
                _refresh_ui()
                return f"Saved note: {note_text}"

        if any(token in q_lower for token in ["show notes", "recent notes", "my notes"]):
            return _format_note_list(get_recent_notes(limit=5))

        note_search = re.search(r"(?:find|search) note[s]?(?: for)?[:\s]+(.+)", q_lower)
        if note_search:
            term = q[note_search.start(1):].strip().rstrip(".")
            matches = search_notes(term, limit=5)
            if not matches:
                return f"I could not find a saved note matching '{term}', Sir."
            return _format_note_list(matches)

        reminder_in = re.search(r"remind me in (\d+)\s+(minute|minutes|hour|hours)\s+to\s+(.+)", q_lower)
        if reminder_in:
            value = int(reminder_in.group(1))
            unit = reminder_in.group(2)
            task_text = q[reminder_in.start(3):].strip().rstrip(".")
            delta = timedelta(hours=value) if unit.startswith("hour") else timedelta(minutes=value)
            remind_at = datetime.now() + delta
            reminder_id = create_reminder(task_text, remind_at, source="plugin_organizer")
            _refresh_ui()
            return f"Reminder #{reminder_id} set for {remind_at.strftime('%b %d at %I:%M %p').replace(' 0', ' ')}."

        reminder_at = re.search(r"remind me (today|tomorrow)?\s*at\s+([0-9: ]+(?:am|pm)?)\s+to\s+(.+)", q_lower)
        if reminder_at:
            day_word = reminder_at.group(1) or "today"
            remind_at = _parse_clock(reminder_at.group(2), _parse_relative_day(day_word))
            if remind_at is None:
                return "I could not understand that reminder time, Sir."
            if remind_at <= datetime.now():
                remind_at += timedelta(days=1)
            task_text = q[reminder_at.start(3):].strip().rstrip(".")
            reminder_id = create_reminder(task_text, remind_at, source="plugin_organizer")
            _refresh_ui()
            return f"Reminder #{reminder_id} set for {remind_at.strftime('%b %d at %I:%M %p').replace(' 0', ' ')}."

        if any(token in q_lower for token in ["show reminders", "my reminders", "upcoming reminders"]):
            return _format_reminder_list(list_reminders(status="pending", limit=6))

        cancel_match = re.search(r"cancel reminder\s+#?(\d+)", q_lower)
        if cancel_match:
            cancelled = cancel_reminder(int(cancel_match.group(1)))
            if not cancelled:
                return "I could not find that reminder, Sir."
            _refresh_ui()
            return f"Cancelled reminder #{cancelled['id']}."

        event_patterns = [
            r"(?:schedule|add event|create event)\s+(.+?)\s+(today|tomorrow)\s+at\s+([0-9: ]+(?:am|pm)?)$",
            r"(?:schedule|add event|create event)\s+(.+?)\s+on\s+(\d{4}-\d{2}-\d{2})\s+(?:at\s+)?(\d{1,2}:\d{2})$",
        ]
        for pattern in event_patterns:
            match = re.search(pattern, q_lower)
            if not match:
                continue
            title = q[match.start(1):match.end(1)].strip()
            if "-" in match.group(2):
                starts_at = datetime.strptime(f"{match.group(2)} {match.group(3)}", "%Y-%m-%d %H:%M")
            else:
                starts_at = _parse_clock(match.group(3), _parse_relative_day(match.group(2)))
            if starts_at is None:
                return "I could not understand that event time, Sir."
            create_event(title, starts_at, source="plugin_organizer")
            _refresh_ui()
            return f"Scheduled {title} for {starts_at.strftime('%b %d at %I:%M %p').replace(' 0', ' ')}."

        if any(token in q_lower for token in ["my agenda", "what's on my agenda", "my schedule", "today's plan", "agenda"]):
            return _format_agenda(get_agenda(limit=8))

        if "list contacts" in q_lower:
            return _format_contacts(list_contacts(limit=6))

        contact_match = re.search(r"(?:find|show) contact[:\s]+(.+)", q_lower)
        if contact_match:
            keyword = q[contact_match.start(1):].strip().rstrip(".")
            return _format_contacts(find_contacts(keyword, limit=5))

        return ""

