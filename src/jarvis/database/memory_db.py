"""
==========================================================================
  JARVIS PHASE 7: PERSISTENT MEMORY DATABASE
  ────────────────────────────────────────────
  
  This module gives Jarvis a REAL brain — conversations survive restarts.
  
  TABLES:
  ───────
  1. conversations    — Groups of messages (sessions)
  2. messages         — Individual messages with timestamps
  3. topics           — Tags for conversations (coding, study, personal)
  4. user_profile     — Learn user preferences over time
  5. activity_log     — Track every command for analytics
  6. context_cache    — Quick-access cached summaries
  
  Iron Man analogy: This is JARVIS's long-term memory core.
  Tony says "Pull up the data from last Tuesday" — and JARVIS can.
==========================================================================
"""

import sqlite3
import os
import json
from datetime import datetime, timedelta
from jarvis.core.logger import logger

# Database path
DB_PATH = os.path.join("data", "database", "jarvis.db")


def get_connection():
    """Get a thread-safe database connection."""
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row  # Return dict-like rows
    conn.execute("PRAGMA journal_mode=WAL")  # Better concurrent access
    conn.execute("PRAGMA foreign_keys=ON")
    return conn


def _ensure_column(cursor, table_name, column_name, column_def):
    existing = [row[1] for row in cursor.execute(f"PRAGMA table_info({table_name})").fetchall()]
    if column_name not in existing:
        cursor.execute(f"ALTER TABLE {table_name} ADD COLUMN {column_name} {column_def}")


def init_phase7_tables():
    """Create all Phase 7 database tables."""
    conn = get_connection()
    cursor = conn.cursor()
    
    # ── Conversations table ──
    # Each "session" with Jarvis gets its own conversation record
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS conversations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            started_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            ended_at TIMESTAMP,
            summary TEXT,
            mood TEXT DEFAULT 'neutral',
            topic TEXT DEFAULT 'general',
            message_count INTEGER DEFAULT 0
        )
    """)
    
    # ── Messages table ──
    # Every single thing said — user or assistant
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            conversation_id INTEGER,
            role TEXT NOT NULL CHECK(role IN ('user', 'assistant', 'system')),
            content TEXT NOT NULL,
            timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            intent TEXT,
            mood TEXT,
            tokens_used INTEGER DEFAULT 0,
            FOREIGN KEY (conversation_id) REFERENCES conversations(id)
        )
    """)
    
    # ── Topics table ──
    # Tag conversations with multiple topics
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS topics (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            conversation_id INTEGER,
            topic TEXT NOT NULL,
            confidence REAL DEFAULT 1.0,
            FOREIGN KEY (conversation_id) REFERENCES conversations(id)
        )
    """)
    
    # ── User Profile table ──
    # Key-value store for user preferences and patterns
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS user_profile (
            key TEXT PRIMARY KEY,
            value TEXT NOT NULL,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            access_count INTEGER DEFAULT 1
        )
    """)
    
    # ── Activity Log table ──
    # Track every command for analytics and learning
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS activity_log (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            action TEXT NOT NULL,
            query TEXT,
            result TEXT,
            duration_ms INTEGER,
            success INTEGER DEFAULT 1
        )
    """)
    _ensure_column(cursor, "activity_log", "source", "TEXT DEFAULT 'unknown'")
    _ensure_column(cursor, "activity_log", "client_id", "TEXT")
    _ensure_column(cursor, "activity_log", "client_host", "TEXT")
    _ensure_column(cursor, "activity_log", "error", "TEXT")
    _ensure_column(cursor, "activity_log", "approval_required", "INTEGER DEFAULT 0")
    _ensure_column(cursor, "activity_log", "approval_status", "TEXT DEFAULT 'not_required'")

    # ── Client Profiles table ──
    # Persist companion device policy and last-seen metadata.
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS client_profiles (
            client_id TEXT PRIMARY KEY,
            label TEXT,
            companion_type TEXT DEFAULT 'api',
            platform TEXT,
            allow_commands INTEGER DEFAULT 1,
            allow_desktop INTEGER DEFAULT 0,
            allow_sensitive INTEGER DEFAULT 0,
            allow_runtime_control INTEGER DEFAULT 0,
            blocked INTEGER DEFAULT 0,
            notes TEXT,
            metadata TEXT,
            registered_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            last_seen_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            last_source TEXT DEFAULT 'unknown',
            last_host TEXT,
            last_network_tier TEXT DEFAULT 'remote'
        )
    """)

    # ── Automation Events table ──
    # Durable event bus for platform workflows and trigger rules.
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS automation_events (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            event_type TEXT NOT NULL,
            source TEXT DEFAULT 'runtime',
            payload TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # ── Workflow Runs table ──
    # Track multi-step platform workflow execution.
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS workflow_runs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            workflow_key TEXT NOT NULL,
            source TEXT DEFAULT 'unknown',
            status TEXT DEFAULT 'started',
            started_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            finished_at TIMESTAMP,
            step_count INTEGER DEFAULT 0,
            success_count INTEGER DEFAULT 0,
            summary TEXT,
            payload TEXT
        )
    """)

    # ── Agentic Operator task tables ──
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS task_runs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            goal TEXT NOT NULL,
            source TEXT DEFAULT 'unknown',
            status TEXT DEFAULT 'queued',
            assigned_agent TEXT DEFAULT 'central_operator',
            parent_task_id INTEGER,
            client_id TEXT,
            client_host TEXT,
            compatibility_mode INTEGER DEFAULT 0,
            summary TEXT,
            error TEXT,
            payload TEXT,
            result_payload TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            started_at TIMESTAMP,
            finished_at TIMESTAMP
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS task_steps (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            task_run_id INTEGER NOT NULL,
            parent_step_id INTEGER,
            step_index INTEGER DEFAULT 0,
            step_type TEXT NOT NULL,
            title TEXT NOT NULL,
            status TEXT DEFAULT 'pending',
            agent_id TEXT,
            tool_name TEXT,
            input_payload TEXT,
            output_payload TEXT,
            error TEXT,
            approval_request_id INTEGER,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            started_at TIMESTAMP,
            finished_at TIMESTAMP,
            FOREIGN KEY (task_run_id) REFERENCES task_runs(id)
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS task_artifacts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            task_run_id INTEGER NOT NULL,
            step_id INTEGER,
            artifact_type TEXT NOT NULL,
            label TEXT NOT NULL,
            path TEXT,
            content_text TEXT,
            payload TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (task_run_id) REFERENCES task_runs(id)
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS approval_requests (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            task_run_id INTEGER NOT NULL,
            step_id INTEGER,
            approval_type TEXT NOT NULL,
            action_name TEXT NOT NULL,
            status TEXT DEFAULT 'pending',
            reason TEXT,
            requested_payload TEXT,
            requested_by TEXT DEFAULT 'central_operator',
            decided_by TEXT,
            decision_note TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            decided_at TIMESTAMP,
            FOREIGN KEY (task_run_id) REFERENCES task_runs(id)
        )
    """)
    
    # ── Context Cache table ──
    # Store pre-computed summaries for fast retrieval
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS context_cache (
            key TEXT PRIMARY KEY,
            value TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            expires_at TIMESTAMP
        )
    """)
    
    # ── Indexes for fast queries ──
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_messages_conv ON messages(conversation_id)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_messages_time ON messages(timestamp)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_messages_role ON messages(role)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_topics_conv ON topics(conversation_id)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_topics_topic ON topics(topic)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_activity_time ON activity_log(timestamp)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_activity_action ON activity_log(action)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_activity_source ON activity_log(source)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_activity_client_id ON activity_log(client_id)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_activity_approval_status ON activity_log(approval_status)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_client_profiles_last_seen ON client_profiles(last_seen_at)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_client_profiles_network_tier ON client_profiles(last_network_tier)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_client_profiles_blocked ON client_profiles(blocked)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_automation_events_type ON automation_events(event_type)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_automation_events_time ON automation_events(created_at)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_workflow_runs_key ON workflow_runs(workflow_key)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_workflow_runs_status ON workflow_runs(status)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_workflow_runs_started_at ON workflow_runs(started_at)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_task_runs_status ON task_runs(status)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_task_runs_agent ON task_runs(assigned_agent)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_task_runs_created_at ON task_runs(created_at)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_task_steps_task ON task_steps(task_run_id)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_task_steps_status ON task_steps(status)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_task_artifacts_task ON task_artifacts(task_run_id)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_task_artifacts_step ON task_artifacts(step_id)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_approval_requests_task ON approval_requests(task_run_id)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_approval_requests_status ON approval_requests(status)")
    
    conn.commit()
    conn.close()
    logger.info("✅ Phase 7 database tables initialized")


# ── Initialize on import ──
init_phase7_tables()
