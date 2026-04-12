"""
Voice task management with dashboard sync and planner-backed storage.
"""

from __future__ import annotations

import re
from datetime import datetime, timedelta

from jarvis.plugins.base import JarvisPlugin
from jarvis.services.planner import (
    clear_completed_tasks,
    complete_task,
    create_task,
    delete_task,
    get_tasks,
)
from jarvis.utils.eel_compat import eel


def _parse_due_phrase(phrase):
    text = " ".join(str(phrase or "").strip().lower().split())
    if not text:
        return None

    now = datetime.now()
    base_date = now.date()
    default_hour = 18
    default_minute = 0

    if text.startswith("tomorrow"):
        base_date = (now + timedelta(days=1)).date()
        text = text[len("tomorrow"):].strip()
    elif text.startswith("today"):
        base_date = now.date()
        text = text[len("today"):].strip()
    elif re.fullmatch(r"\d{4}-\d{2}-\d{2}", text):
        return datetime.strptime(text, "%Y-%m-%d").replace(hour=default_hour, minute=default_minute)
    elif re.fullmatch(r"\d{4}-\d{2}-\d{2}\s+\d{1,2}:\d{2}", text):
        return datetime.strptime(text, "%Y-%m-%d %H:%M")

    text = text.removeprefix("at ").strip()
    if not text:
        return datetime.combine(base_date, datetime.min.time()).replace(hour=default_hour, minute=default_minute)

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

    due = datetime.combine(base_date, datetime.min.time()).replace(hour=hour, minute=minute)
    if due <= now and base_date == now.date():
        due += timedelta(days=1)
    return due


def _extract_task_details(raw_text):
    text = str(raw_text or "").strip()
    if not text:
        return "", None

    match = re.search(r"\s+by\s+(.+)$", text, re.IGNORECASE)
    if not match:
        return text, None

    due_phrase = match.group(1).strip().rstrip(".")
    due_at = _parse_due_phrase(due_phrase)
    if due_at is None:
        return text, None
    return text[: match.start()].strip().rstrip(",."), due_at


def _task_label(task):
    due = task.get("due_label")
    if due and not task.get("done"):
        return f"{task['text']} [{due}]"
    return task["text"]


def _refresh_ui():
    try:
        eel.updateTaskPanel(get_tasks(include_completed=True, limit=50))
    except Exception:
        pass


def _add_task(text):
    task_text, due_at = _extract_task_details(text)
    if not task_text:
        return "I need the task details before I can save it, Sir."
    create_task(task_text, due_at=due_at, source="plugin_task_manager")
    _refresh_ui()
    if due_at:
        return f"Task added: {task_text}. Due {due_at.strftime('%b %d at %I:%M %p').replace(' 0', ' ')}."
    return f"Task added: {task_text}"


def _list_tasks():
    tasks = get_tasks(include_completed=False, limit=10)
    if not tasks:
        return "You have no pending tasks, Sir. Your schedule is clear."

    count = len(tasks)
    response = f"You have {count} pending task{'s' if count != 1 else ''}. "
    for index, task in enumerate(tasks[:5], 1):
        response += f"{index}. {_task_label(task)}. "
    if count > 5:
        response += f"And {count - 5} more. Say 'show my tasks' to see all in the panel."
    return response


def _mark_done(keyword):
    matched = complete_task(keyword=keyword)
    if not matched:
        return f"I couldn't find a pending task matching '{keyword}', Sir."
    _refresh_ui()
    return f"Marked as done: {matched['text']}. Good work, Sir."


def _delete_task(keyword):
    matched = delete_task(keyword=keyword)
    if not matched:
        return f"No task found matching '{keyword}', Sir."
    _refresh_ui()
    return f"Task deleted: {matched['text']}"


def _clear_done():
    cleared = clear_completed_tasks()
    _refresh_ui()
    if not cleared:
        return "There were no completed tasks to clear."
    return "All completed tasks have been cleared."


@eel.expose
def js_add_task(text):
    return _add_task(str(text or "").strip())


@eel.expose
def js_mark_done(task_id):
    complete_task(task_id=task_id)
    _refresh_ui()


@eel.expose
def js_delete_task(task_id):
    delete_task(task_id=task_id)
    _refresh_ui()


@eel.expose
def js_get_tasks():
    return get_tasks(include_completed=True, limit=50)


class TaskPlugin(JarvisPlugin):
    """Voice-controlled to-do task list with live dashboard panel."""

    def __init__(self):
        super().__init__(
            name="Task Manager",
            keywords=[
                "add task", "create task", "new task", "add to do",
                "add a task", "i need to",
                "my tasks", "show tasks", "list tasks", "to do list",
                "what are my tasks", "how many tasks",
                "mark done", "complete task", "task done", "finish task",
                "delete task", "remove task", "cancel task",
                "clear completed", "clear done tasks", "clear all tasks",
            ],
            description="Voice task management with due dates and dashboard sync",
        )

    def execute(self, query):
        q = query.lower().strip()

        add_patterns = [
            r"add task[:\s]+(.+)",
            r"add a task[:\s]+(.+)",
            r"new task[:\s]+(.+)",
            r"create task[:\s]+(.+)",
            r"i need to (.+)",
        ]
        for pattern in add_patterns:
            match = re.search(pattern, q)
            if match:
                task_text = match.group(1).strip().rstrip(".")
                return _add_task(task_text.capitalize())

        if any(k in q for k in ["my tasks", "show tasks", "list tasks", "to do", "what are my tasks", "how many tasks", "pending tasks"]):
            return _list_tasks()

        done_patterns = [
            r"mark done[:\s]+(.+)",
            r"complete task[:\s]+(.+)",
            r"task done[:\s]+(.+)",
            r"finish task[:\s]+(.+)",
            r"mark (.+) as done",
            r"done with (.+)",
        ]
        for pattern in done_patterns:
            match = re.search(pattern, q)
            if match:
                return _mark_done(match.group(1).strip())

        delete_patterns = [
            r"delete task[:\s]+(.+)",
            r"remove task[:\s]+(.+)",
            r"cancel task[:\s]+(.+)",
        ]
        for pattern in delete_patterns:
            match = re.search(pattern, q)
            if match:
                return _delete_task(match.group(1).strip())

        if any(k in q for k in ["clear completed", "clear done", "remove completed"]):
            return _clear_done()

        return _list_tasks()

