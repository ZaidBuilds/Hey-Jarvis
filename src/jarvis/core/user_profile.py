"""
==========================================================================
  JARVIS PHASE 7: USER PROFILE & LEARNING ENGINE
  ────────────────────────────────────────────────
  
  Jarvis learns about YOU over time.
  
  WHAT IT TRACKS:
  ───────────────
  - Your most-used commands (to optimize responses)
  - Your active hours (morning person vs night owl)
  - Your favorite topics (coding, study, personal)
  - Your preferences (verbosity, formality, humor level)
  - Usage patterns (what days you use Jarvis most)
  
  Iron Man equivalent:
  JARVIS knows Tony prefers working at night, likes AC/DC,
  and needs coffee reminders every 3 hours.
==========================================================================
"""

import json
from datetime import datetime
from jarvis.database.memory_db import get_connection
from jarvis.core.logger import logger


class UserProfile:
    """
    Tracks and learns user preferences and patterns.
    
    USAGE:
    ──────
    profile = UserProfile()
    profile.track_command("open_app", "Visual Studio Code")
    profile.set_preference("verbosity", "concise")
    
    top_apps = profile.get_top_commands()
    active_hours = profile.get_active_hours()
    """
    
    def __init__(self):
        self._cache = {}  # In-memory cache for fast access
        self._load_cache()
    
    def _load_cache(self):
        """Load profile data into memory for fast access."""
        conn = get_connection()
        try:
            # We use positional column access to be immune to sqlite3.Row dict-access bugs
            rows = conn.execute("SELECT key, value FROM user_profile").fetchall()
            for row in rows:
                try:
                    # Try both dict access and index access for robustness
                    if isinstance(row, dict):
                        k, v = row.get("key"), row.get("value")
                    else:
                        try:
                            k, v = row["key"], row["value"]
                        except:
                            k, v = row[0], row[1]
                    
                    if k is None:
                        continue

                    try:
                        self._cache[k] = json.loads(v)
                    except (json.JSONDecodeError, TypeError):
                        self._cache[k] = v
                except Exception:
                    continue
        except Exception as e:
            logger.error(f"Failed to load user profile: {e}")
        finally:
            conn.close()
    
    # ═══════════════════════════════════════════════
    #  PREFERENCE MANAGEMENT
    # ═══════════════════════════════════════════════
    
    def set_preference(self, key, value):
        """Set a user preference."""
        self._cache[key] = value
        conn = get_connection()
        try:
            value_str = json.dumps(value) if not isinstance(value, str) else value
            conn.execute(
                """INSERT OR REPLACE INTO user_profile (key, value, updated_at, access_count)
                   VALUES (?, ?, ?, COALESCE(
                       (SELECT access_count FROM user_profile WHERE key = ?), 0
                   ) + 1)""",
                (key, value_str, datetime.now().isoformat(), key)
            )
            conn.commit()
        except Exception as e:
            logger.error(f"Failed to set preference: {e}")
        finally:
            conn.close()
    
    def get_preference(self, key, default=None):
        """Get a user preference."""
        return self._cache.get(key, default)
    
    # ═══════════════════════════════════════════════
    #  ACTIVITY TRACKING
    # ═══════════════════════════════════════════════
    
    def track_command(
        self,
        action,
        query="",
        duration_ms=0,
        success=True,
        result=None,
        source="unknown",
        client_id=None,
        client_host=None,
        error=None,
        approval_required=False,
        approval_status="not_required",
    ):
        """
        Log a command execution for analytics.
        
        This builds up a picture of how the user uses Jarvis.
        """
        conn = get_connection()
        try:
            conn.execute(
                """INSERT INTO activity_log (
                       action, query, result, duration_ms, success, timestamp,
                       source, client_id, client_host, error,
                       approval_required, approval_status
                   ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    action,
                    query,
                    result,
                    duration_ms,
                    1 if success else 0,
                    datetime.now().isoformat(),
                    source,
                    client_id,
                    client_host,
                    error,
                    1 if approval_required else 0,
                    approval_status or "not_required",
                )
            )
            conn.commit()
        except Exception as e:
            logger.error(f"Failed to track command: {e}")
        finally:
            conn.close()
    
    def get_top_commands(self, limit=10):
        """Get the user's most-used commands."""
        conn = get_connection()
        try:
            results = conn.execute(
                """SELECT action, COUNT(*) as count
                   FROM activity_log
                   GROUP BY action
                   ORDER BY count DESC
                   LIMIT ?""",
                (limit,)
            ).fetchall()
            return [dict(r) for r in results]
        except Exception as e:
            logger.error(f"Failed to get top commands: {e}")
            return []
        finally:
            conn.close()
    
    def get_active_hours(self):
        """
        Analyze when the user is most active.
        Returns a dict of hour → command count.
        """
        conn = get_connection()
        try:
            results = conn.execute(
                """SELECT strftime('%H', timestamp) as hour, COUNT(*) as count
                   FROM activity_log
                   GROUP BY hour
                   ORDER BY count DESC"""
            ).fetchall()
            return {r["hour"]: r["count"] for r in results}
        except Exception as e:
            logger.error(f"Failed to get active hours: {e}")
            return {}
        finally:
            conn.close()
    
    def get_usage_stats(self):
        """Get overall usage statistics."""
        conn = get_connection()
        try:
            total_commands = conn.execute(
                "SELECT COUNT(*) FROM activity_log"
            ).fetchone()[0]
            
            today_commands = conn.execute(
                "SELECT COUNT(*) FROM activity_log WHERE date(timestamp) = date('now')"
            ).fetchone()[0]
            
            top_action = conn.execute(
                """SELECT action, COUNT(*) as c FROM activity_log 
                   GROUP BY action ORDER BY c DESC LIMIT 1"""
            ).fetchone()
            
            return {
                "total_commands": total_commands,
                "today_commands": today_commands,
                "favorite_action": dict(top_action) if top_action else None,
            }
        except Exception as e:
            logger.error(f"Failed to get usage stats: {e}")
            return {}
        finally:
            conn.close()

    def get_recent_command_history(self, limit=12):
        conn = get_connection()
        try:
            results = conn.execute(
                """SELECT id, timestamp, source, client_id, client_host, action, query,
                          duration_ms, success, error, approval_required, approval_status
                   FROM activity_log
                   ORDER BY id DESC
                   LIMIT ?""",
                (int(limit),)
            ).fetchall()
            return [
                {
                    "id": row["id"],
                    "timestamp": row["timestamp"],
                    "source": row["source"] or "unknown",
                    "client_id": row["client_id"],
                    "client_host": row["client_host"],
                    "action": row["action"],
                    "query": row["query"],
                    "duration_ms": row["duration_ms"] or 0,
                    "success": bool(row["success"]),
                    "error": row["error"],
                    "approval_required": bool(row["approval_required"]),
                    "approval_status": row["approval_status"] or "not_required",
                }
                for row in results
            ]
        except Exception as e:
            logger.error(f"Failed to get recent command history: {e}")
            return []
        finally:
            conn.close()

    def get_command_metrics(self, window_hours=24):
        conn = get_connection()
        try:
            hours = max(1, int(window_hours))
            total_row = conn.execute(
                """SELECT
                       COUNT(*) as total,
                       SUM(CASE WHEN success = 1 THEN 1 ELSE 0 END) as success_count,
                       SUM(CASE WHEN success = 0 THEN 1 ELSE 0 END) as failure_count,
                       AVG(CASE WHEN duration_ms > 0 THEN duration_ms END) as avg_duration_ms,
                       SUM(CASE WHEN approval_required = 1 THEN 1 ELSE 0 END) as approval_count,
                       SUM(CASE WHEN approval_status = 'denied' THEN 1 ELSE 0 END) as denied_count
                   FROM activity_log
                   WHERE timestamp >= datetime('now', ?)""",
                (f"-{hours} hours",)
            ).fetchone()

            by_source_rows = conn.execute(
                """SELECT source, COUNT(*) as count
                   FROM activity_log
                   WHERE timestamp >= datetime('now', ?)
                   GROUP BY source
                   ORDER BY count DESC""",
                (f"-{hours} hours",)
            ).fetchall()

            top_action_rows = conn.execute(
                """SELECT action, COUNT(*) as count
                   FROM activity_log
                   WHERE timestamp >= datetime('now', ?)
                   GROUP BY action
                   ORDER BY count DESC
                   LIMIT 5""",
                (f"-{hours} hours",)
            ).fetchall()

            total = int(total_row["total"] or 0)
            success_count = int(total_row["success_count"] or 0)
            failure_count = int(total_row["failure_count"] or 0)
            denied_count = int(total_row["denied_count"] or 0)

            return {
                "window_hours": hours,
                "total_commands": total,
                "success_count": success_count,
                "failure_count": failure_count,
                "denied_count": denied_count,
                "approval_count": int(total_row["approval_count"] or 0),
                "success_rate": round((success_count / total) * 100, 1) if total else 0.0,
                "avg_duration_ms": int(total_row["avg_duration_ms"] or 0),
                "source_breakdown": [
                    {"source": row["source"] or "unknown", "count": row["count"]}
                    for row in by_source_rows
                ],
                "top_actions": [
                    {"action": row["action"], "count": row["count"]}
                    for row in top_action_rows
                ],
            }
        except Exception as e:
            logger.error(f"Failed to get command metrics: {e}")
            return {
                "window_hours": max(1, int(window_hours)),
                "total_commands": 0,
                "success_count": 0,
                "failure_count": 0,
                "denied_count": 0,
                "approval_count": 0,
                "success_rate": 0.0,
                "avg_duration_ms": 0,
                "source_breakdown": [],
                "top_actions": [],
            }
        finally:
            conn.close()
    
    def get_profile_summary(self):
        """
        Generate a summary of the user for AI context.
        """
        stats = self.get_usage_stats()
        active_hours = self.get_active_hours()
        top_cmds = self.get_top_commands(5)
        
        peak_hour = max(active_hours, key=active_hours.get) if active_hours else None
        
        parts = []
        if stats.get("total_commands", 0) > 10:
            parts.append(f"User has given {stats['total_commands']} commands total.")
        if top_cmds:
            cmd_list = ", ".join(c["action"] for c in top_cmds[:3])
            parts.append(f"Most used commands: {cmd_list}.")
        if peak_hour:
            hour_int = int(peak_hour)
            if hour_int < 6:
                parts.append("User is a night owl, most active in the early hours.")
            elif hour_int < 12:
                parts.append("User is most active in the morning.")
            elif hour_int < 18:
                parts.append("User is most active in the afternoon.")
            else:
                parts.append("User is most active in the evening.")
        
        verbosity = self.get_preference("verbosity")
        if verbosity:
            parts.append(f"Preferred response style: {verbosity}.")
        
        return " ".join(parts) if parts else None


# ═══════════════════════════════════════════════
#  GLOBAL INSTANCE
# ═══════════════════════════════════════════════

user_profile = UserProfile()
