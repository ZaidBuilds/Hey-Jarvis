"""
Planner and organizer storage for tasks, notes, reminders, agenda items, and contacts.
"""

from __future__ import annotations

import threading
import time
from datetime import datetime, timedelta

from jarvis.core.logger import logger, log_system_action
from jarvis.database.memory_db import _ensure_column, get_connection


DB_TIME_FORMAT = "%Y-%m-%d %H:%M:%S"
REMINDER_POLL_SECONDS = 5

_monitor_lock = threading.Lock()
_monitor_started = False


def _now():
    return datetime.now()


def _db_timestamp(value: datetime | None = None):
    return (value or _now()).strftime(DB_TIME_FORMAT)


def _parse_timestamp(value):
    if not value:
        return None
    text = str(value).strip().replace("T", " ")
    try:
        return datetime.fromisoformat(text)
    except ValueError:
        try:
            return datetime.strptime(text[:19], DB_TIME_FORMAT)
        except ValueError:
            return None


def _humanize_timestamp(value):
    dt = _parse_timestamp(value)
    if not dt:
        return None
    now = _now()
    today = now.date()
    tomorrow = (now + timedelta(days=1)).date()
    time_part = dt.strftime("%I:%M %p").lstrip("0")
    if dt.date() == today:
        return f"Today {time_part}"
    if dt.date() == tomorrow:
        return f"Tomorrow {time_part}"
    return dt.strftime("%b %d %I:%M %p").replace(" 0", " ")


def init_planner_tables():
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS tasks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            text TEXT NOT NULL,
            done INTEGER DEFAULT 0,
            created TEXT DEFAULT CURRENT_TIMESTAMP,
            note TEXT DEFAULT ''
        )
        """
    )
    _ensure_column(cursor, "tasks", "due_at", "TEXT")
    _ensure_column(cursor, "tasks", "priority", "TEXT DEFAULT 'normal'")
    _ensure_column(cursor, "tasks", "source", "TEXT DEFAULT 'unknown'")
    _ensure_column(cursor, "tasks", "updated_at", "TEXT DEFAULT CURRENT_TIMESTAMP")

    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS planner_notes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            text TEXT NOT NULL,
            category TEXT DEFAULT 'general',
            source TEXT DEFAULT 'unknown',
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
        """
    )

    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS planner_reminders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            task TEXT NOT NULL,
            remind_at TEXT NOT NULL,
            status TEXT DEFAULT 'pending',
            source TEXT DEFAULT 'unknown',
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            triggered_at TEXT
        )
        """
    )

    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS planner_events (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            starts_at TEXT NOT NULL,
            note TEXT DEFAULT '',
            source TEXT DEFAULT 'unknown',
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
        """
    )

    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS contacts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            mobile_no TEXT,
            email TEXT,
            address TEXT
        )
        """
    )

    cursor.execute("CREATE INDEX IF NOT EXISTS idx_tasks_done ON tasks(done)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_tasks_due_at ON tasks(due_at)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_notes_created_at ON planner_notes(created_at)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_reminders_status ON planner_reminders(status)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_reminders_due ON planner_reminders(remind_at)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_events_starts_at ON planner_events(starts_at)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_contacts_name ON contacts(name)")

    conn.commit()
    conn.close()


def _task_row_to_dict(row):
    return {
        "id": row["id"],
        "text": row["text"],
        "done": bool(row["done"]),
        "note": row["note"] or "",
        "priority": row["priority"] or "normal",
        "source": row["source"] or "unknown",
        "created_at": row["created"],
        "updated_at": row["updated_at"] or row["created"],
        "due_at": row["due_at"],
        "due_label": _humanize_timestamp(row["due_at"]),
    }


def _note_row_to_dict(row):
    return {
        "id": row["id"],
        "text": row["text"],
        "category": row["category"] or "general",
        "source": row["source"] or "unknown",
        "created_at": row["created_at"],
        "created_label": _humanize_timestamp(row["created_at"]),
    }


def _reminder_row_to_dict(row):
    return {
        "id": row["id"],
        "task": row["task"],
        "status": row["status"] or "pending",
        "source": row["source"] or "unknown",
        "remind_at": row["remind_at"],
        "remind_label": _humanize_timestamp(row["remind_at"]),
        "created_at": row["created_at"],
        "triggered_at": row["triggered_at"],
    }


def _event_row_to_dict(row):
    return {
        "id": row["id"],
        "title": row["title"],
        "note": row["note"] or "",
        "source": row["source"] or "unknown",
        "starts_at": row["starts_at"],
        "starts_label": _humanize_timestamp(row["starts_at"]),
        "created_at": row["created_at"],
    }


def create_task(text, due_at=None, priority="normal", note="", source="unknown"):
    clean_text = str(text or "").strip()
    if not clean_text:
        raise ValueError("missing_task_text")

    conn = get_connection()
    try:
        conn.execute(
            """
            INSERT INTO tasks (text, done, created, note, due_at, priority, source, updated_at)
            VALUES (?, 0, ?, ?, ?, ?, ?, ?)
            """,
            (
                clean_text,
                _db_timestamp(),
                str(note or "").strip(),
                _db_timestamp(due_at) if isinstance(due_at, datetime) else (str(due_at or "").strip() or None),
                str(priority or "normal").strip() or "normal",
                str(source or "unknown").strip() or "unknown",
                _db_timestamp(),
            ),
        )
        conn.commit()
    finally:
        conn.close()
    log_system_action("task_created", {"text": clean_text})
    try:
        from jarvis.services.events import emit_event

        emit_event(
            "planner.task_created",
            source=str(source or "unknown").strip() or "unknown",
            payload={
                "text": clean_text,
                "due_at": _db_timestamp(due_at) if isinstance(due_at, datetime) else (str(due_at or "").strip() or None),
                "priority": str(priority or "normal").strip() or "normal",
            },
        )
    except Exception:
        pass
    return clean_text


def get_tasks(include_completed=True, limit=None):
    conn = get_connection()
    try:
        query = """
            SELECT id, text, done, created, note, due_at, priority, source, updated_at
            FROM tasks
        """
        params = []
        if not include_completed:
            query += " WHERE done = 0"
        query += " ORDER BY done ASC, CASE WHEN due_at IS NULL THEN 1 ELSE 0 END, due_at ASC, id DESC"
        if limit:
            query += " LIMIT ?"
            params.append(int(limit))
        rows = conn.execute(query, params).fetchall()
        return [_task_row_to_dict(row) for row in rows]
    finally:
        conn.close()


def get_pending_task_count():
    conn = get_connection()
    try:
        row = conn.execute("SELECT COUNT(*) AS count FROM tasks WHERE done = 0").fetchone()
        return int(row["count"] or 0)
    finally:
        conn.close()


def get_pending_reminder_count():
    conn = get_connection()
    try:
        row = conn.execute(
            "SELECT COUNT(*) AS count FROM planner_reminders WHERE status = 'pending'"
        ).fetchone()
        return int(row["count"] or 0)
    finally:
        conn.close()


def complete_task(task_id=None, keyword=None):
    conn = get_connection()
    try:
        row = None
        if task_id is not None:
            row = conn.execute("SELECT id, text FROM tasks WHERE id = ?", (int(task_id),)).fetchone()
        elif keyword:
            pattern = f"%{str(keyword).strip().lower()}%"
            row = conn.execute(
                "SELECT id, text FROM tasks WHERE done = 0 AND LOWER(text) LIKE ? ORDER BY id DESC LIMIT 1",
                (pattern,),
            ).fetchone()
        if not row:
            return None
        conn.execute(
            "UPDATE tasks SET done = 1, updated_at = ? WHERE id = ?",
            (_db_timestamp(), row["id"]),
        )
        conn.commit()
        return {"id": row["id"], "text": row["text"]}
    finally:
        conn.close()


def delete_task(task_id=None, keyword=None):
    conn = get_connection()
    try:
        row = None
        if task_id is not None:
            row = conn.execute("SELECT id, text FROM tasks WHERE id = ?", (int(task_id),)).fetchone()
        elif keyword:
            pattern = f"%{str(keyword).strip().lower()}%"
            row = conn.execute(
                "SELECT id, text FROM tasks WHERE LOWER(text) LIKE ? ORDER BY done ASC, id DESC LIMIT 1",
                (pattern,),
            ).fetchone()
        if not row:
            return None
        conn.execute("DELETE FROM tasks WHERE id = ?", (row["id"],))
        conn.commit()
        return {"id": row["id"], "text": row["text"]}
    finally:
        conn.close()


def clear_completed_tasks():
    conn = get_connection()
    try:
        row = conn.execute("SELECT COUNT(*) AS count FROM tasks WHERE done = 1").fetchone()
        conn.execute("DELETE FROM tasks WHERE done = 1")
        conn.commit()
        return int(row["count"] or 0)
    finally:
        conn.close()


def create_note(text, category="general", source="unknown"):
    clean_text = str(text or "").strip()
    if not clean_text:
        raise ValueError("missing_note_text")

    conn = get_connection()
    try:
        conn.execute(
            "INSERT INTO planner_notes (text, category, source, created_at) VALUES (?, ?, ?, ?)",
            (
                clean_text,
                str(category or "general").strip() or "general",
                str(source or "unknown").strip() or "unknown",
                _db_timestamp(),
            ),
        )
        conn.commit()
    finally:
        conn.close()
    log_system_action("note_saved", {"length": len(clean_text)})
    try:
        from jarvis.services.events import emit_event

        emit_event(
            "planner.note_created",
            source=str(source or "unknown").strip() or "unknown",
            payload={"text": clean_text, "category": str(category or "general").strip() or "general"},
        )
    except Exception:
        pass
    return clean_text


def get_recent_notes(limit=5):
    conn = get_connection()
    try:
        rows = conn.execute(
            """
            SELECT id, text, category, source, created_at
            FROM planner_notes
            ORDER BY id DESC
            LIMIT ?
            """,
            (int(limit),),
        ).fetchall()
        return [_note_row_to_dict(row) for row in rows]
    finally:
        conn.close()


def search_notes(term, limit=5):
    needle = str(term or "").strip().lower()
    if not needle:
        return []
    conn = get_connection()
    try:
        rows = conn.execute(
            """
            SELECT id, text, category, source, created_at
            FROM planner_notes
            WHERE LOWER(text) LIKE ?
            ORDER BY id DESC
            LIMIT ?
            """,
            (f"%{needle}%", int(limit)),
        ).fetchall()
        return [_note_row_to_dict(row) for row in rows]
    finally:
        conn.close()


def create_reminder(task, remind_at, source="unknown"):
    clean_task = str(task or "").strip()
    if not clean_task:
        raise ValueError("missing_reminder_text")
    reminder_time = remind_at if isinstance(remind_at, datetime) else _parse_timestamp(remind_at)
    if reminder_time is None:
        raise ValueError("invalid_reminder_time")

    conn = get_connection()
    try:
        cursor = conn.execute(
            """
            INSERT INTO planner_reminders (task, remind_at, status, source, created_at)
            VALUES (?, ?, 'pending', ?, ?)
            """,
            (clean_task, _db_timestamp(reminder_time), str(source or "unknown").strip() or "unknown", _db_timestamp()),
        )
        reminder_id = int(cursor.lastrowid)
        conn.commit()
    finally:
        conn.close()
    log_system_action("reminder_created", {"task": clean_task, "remind_at": _db_timestamp(reminder_time)})
    try:
        from jarvis.services.events import emit_event

        emit_event(
            "planner.reminder_created",
            source=str(source or "unknown").strip() or "unknown",
            payload={"id": reminder_id, "task": clean_task, "remind_at": _db_timestamp(reminder_time)},
        )
    except Exception:
        pass
    return reminder_id


def list_reminders(status="pending", limit=10):
    conn = get_connection()
    try:
        params = []
        query = """
            SELECT id, task, remind_at, status, source, created_at, triggered_at
            FROM planner_reminders
        """
        if status:
            query += " WHERE status = ?"
            params.append(status)
        query += " ORDER BY remind_at ASC, id ASC"
        if limit:
            query += " LIMIT ?"
            params.append(int(limit))
        rows = conn.execute(query, params).fetchall()
        return [_reminder_row_to_dict(row) for row in rows]
    finally:
        conn.close()


def cancel_reminder(reminder_id):
    conn = get_connection()
    try:
        row = conn.execute(
            "SELECT id, task, status FROM planner_reminders WHERE id = ?",
            (int(reminder_id),),
        ).fetchone()
        if not row:
            return None
        conn.execute(
            "UPDATE planner_reminders SET status = 'cancelled', triggered_at = ? WHERE id = ?",
            (_db_timestamp(), row["id"]),
        )
        conn.commit()
        return {"id": row["id"], "task": row["task"], "status": "cancelled"}
    finally:
        conn.close()


def create_event(title, starts_at, note="", source="unknown"):
    clean_title = str(title or "").strip()
    if not clean_title:
        raise ValueError("missing_event_title")
    start_time = starts_at if isinstance(starts_at, datetime) else _parse_timestamp(starts_at)
    if start_time is None:
        raise ValueError("invalid_event_time")

    conn = get_connection()
    try:
        cursor = conn.execute(
            """
            INSERT INTO planner_events (title, starts_at, note, source, created_at)
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                clean_title,
                _db_timestamp(start_time),
                str(note or "").strip(),
                str(source or "unknown").strip() or "unknown",
                _db_timestamp(),
            ),
        )
        event_id = int(cursor.lastrowid)
        conn.commit()
    finally:
        conn.close()
    try:
        from jarvis.services.events import emit_event

        emit_event(
            "planner.event_created",
            source=str(source or "unknown").strip() or "unknown",
            payload={
                "id": event_id,
                "title": clean_title,
                "starts_at": _db_timestamp(start_time),
                "note": str(note or "").strip(),
            },
        )
    except Exception:
        pass
    return event_id


def list_events(limit=10, days=3):
    conn = get_connection()
    try:
        start = _db_timestamp(_now() - timedelta(hours=1))
        end = _db_timestamp(_now() + timedelta(days=max(1, int(days))))
        rows = conn.execute(
            """
            SELECT id, title, starts_at, note, source, created_at
            FROM planner_events
            WHERE starts_at BETWEEN ? AND ?
            ORDER BY starts_at ASC, id ASC
            LIMIT ?
            """,
            (start, end, int(limit)),
        ).fetchall()
        return [_event_row_to_dict(row) for row in rows]
    finally:
        conn.close()


def list_contacts(limit=10):
    conn = get_connection()
    try:
        rows = conn.execute(
            """
            SELECT id, name, mobile_no, email, address
            FROM contacts
            ORDER BY name COLLATE NOCASE ASC
            LIMIT ?
            """,
            (int(limit),),
        ).fetchall()
        return [dict(row) for row in rows]
    finally:
        conn.close()


def find_contacts(keyword, limit=5):
    needle = str(keyword or "").strip().lower()
    if not needle:
        return []
    conn = get_connection()
    try:
        rows = conn.execute(
            """
            SELECT id, name, mobile_no, email, address
            FROM contacts
            WHERE LOWER(name) LIKE ? OR LOWER(COALESCE(email, '')) LIKE ?
            ORDER BY name COLLATE NOCASE ASC
            LIMIT ?
            """,
            (f"%{needle}%", f"%{needle}%", int(limit)),
        ).fetchall()
        return [dict(row) for row in rows]
    finally:
        conn.close()


def get_agenda(limit=8):
    window_end = _db_timestamp(_now() + timedelta(days=2))
    conn = get_connection()
    try:
        event_rows = conn.execute(
            """
            SELECT 'event' AS item_type, id, title AS label, starts_at AS when_at
            FROM planner_events
            WHERE starts_at BETWEEN ? AND ?
            """,
            (_db_timestamp(_now() - timedelta(hours=1)), window_end),
        ).fetchall()
        reminder_rows = conn.execute(
            """
            SELECT 'reminder' AS item_type, id, task AS label, remind_at AS when_at
            FROM planner_reminders
            WHERE status = 'pending' AND remind_at BETWEEN ? AND ?
            """,
            (_db_timestamp(_now()), window_end),
        ).fetchall()
        task_rows = conn.execute(
            """
            SELECT 'task' AS item_type, id, text AS label, due_at AS when_at
            FROM tasks
            WHERE done = 0 AND due_at IS NOT NULL AND due_at BETWEEN ? AND ?
            """,
            (_db_timestamp(_now() - timedelta(hours=1)), window_end),
        ).fetchall()
    finally:
        conn.close()

    items = []
    for row in list(event_rows) + list(reminder_rows) + list(task_rows):
        items.append(
            {
                "item_type": row["item_type"],
                "id": row["id"],
                "label": row["label"],
                "when_at": row["when_at"],
                "when_label": _humanize_timestamp(row["when_at"]),
            }
        )
    items.sort(key=lambda item: item["when_at"] or "")
    return items[: int(limit)]


def get_planner_snapshot(task_limit=5, reminder_limit=5, note_limit=4, agenda_limit=6):
    tasks = get_tasks(include_completed=False, limit=task_limit)
    reminders = list_reminders(status="pending", limit=reminder_limit)
    notes = get_recent_notes(limit=note_limit)
    agenda = get_agenda(limit=agenda_limit)
    contacts = list_contacts(limit=5)
    return {
        "tasks": {
            "pending_count": get_pending_task_count(),
            "items": tasks,
        },
        "reminders": {
            "pending_count": get_pending_reminder_count(),
            "items": reminders,
        },
        "notes": {
            "count": len(notes),
            "items": notes,
        },
        "agenda": {
            "items": agenda,
        },
        "contacts": {
            "count": len(contacts),
            "items": contacts,
        },
    }


def _trigger_due_reminders():
    conn = get_connection()
    try:
        rows = conn.execute(
            """
            SELECT id, task
            FROM planner_reminders
            WHERE status = 'pending' AND remind_at <= ?
            ORDER BY remind_at ASC, id ASC
            """,
            (_db_timestamp(),),
        ).fetchall()
        if not rows:
            return

        row_ids = [row["id"] for row in rows]
        conn.executemany(
            "UPDATE planner_reminders SET status = 'triggered', triggered_at = ? WHERE id = ?",
            [(_db_timestamp(), row_id) for row_id in row_ids],
        )
        conn.commit()
    finally:
        conn.close()

    for row in rows:
        message = f"Reminder: {row['task']}"
        logger.info(f"⏰ Reminder triggered: {row['task']}")
        try:
            from jarvis.services import ui_bridge

            ui_bridge.display_message(message)
            ui_bridge.receiver_text(message, False)
        except Exception:
            pass
        try:
            from jarvis.audio.tts import speak as tts_speak

            tts_speak(message)
        except Exception:
            pass


def _reminder_monitor_loop():
    while True:
        try:
            _trigger_due_reminders()
        except Exception as exc:
            logger.error(f"Planner reminder monitor error: {exc}")
        time.sleep(REMINDER_POLL_SECONDS)


def start_reminder_monitor():
    global _monitor_started
    with _monitor_lock:
        if _monitor_started:
            return False
        thread = threading.Thread(
            target=_reminder_monitor_loop,
            daemon=True,
            name="JarvisReminderMonitor",
        )
        thread.start()
        _monitor_started = True
        return True


init_planner_tables()
start_reminder_monitor()

