"""
==========================================================================
  JARVIS PHASE 7: PERSISTENT CONVERSATION MEMORY
  ────────────────────────────────────────────────
  
  BEFORE (Phase 1-6):
  ───────────────────
  - Memory was a Python list in RAM
  - Everything was lost on restart
  - No way to recall past conversations
  - Like a goldfish — 10-second memory
  
  AFTER (Phase 7):
  ────────────────
  - All conversations saved to SQLite
  - Jarvis remembers past sessions
  - Can search by topic, date, keywords
  - Can resume conversations
  - Learns your patterns over time
  
  Iron Man equivalent:
  "JARVIS, what did we discuss about the suit's power core last week?"
  → Instant recall of the entire conversation.
==========================================================================
"""

import json
from datetime import datetime, timedelta
from jarvis.database.memory_db import get_connection, init_phase7_tables
from jarvis.core.logger import logger


class PersistentMemory:
    """
    Jarvis's persistent brain — survives restarts, searchable, context-aware.
    
    USAGE:
    ──────
    pm = PersistentMemory()
    pm.start_conversation()
    pm.add_message("user", "What is Python?")
    pm.add_message("assistant", "Python is a programming language...")
    
    # Later, even after restart:
    recent = pm.get_recent_context(limit=5)
    search = pm.search_messages("Python")
    """
    
    def __init__(self, max_active_messages=20):
        """
        Args:
            max_active_messages: How many recent messages to keep in active context
        """
        self.max_active_messages = max_active_messages
        self.current_conversation_id = None
        self._active_messages = []  # Fast in-memory cache of current session
        self._system_prompt = None
        
        # Start a new conversation session
        self.start_conversation()
    
    # ═══════════════════════════════════════════════
    #  CONVERSATION LIFECYCLE
    # ═══════════════════════════════════════════════
    
    def start_conversation(self):
        """Start a new conversation session."""
        conn = get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute(
                "INSERT INTO conversations (started_at) VALUES (?)",
                (datetime.now().isoformat(),)
            )
            self.current_conversation_id = cursor.lastrowid
            conn.commit()
            self._active_messages = []
            logger.info(f"📝 New conversation started (ID: {self.current_conversation_id})")
        except Exception as e:
            logger.error(f"Failed to start conversation: {e}")
        finally:
            conn.close()
    
    def end_conversation(self, summary=None):
        """End the current conversation with an optional summary."""
        if not self.current_conversation_id:
            return
        
        conn = get_connection()
        try:
            # Auto-generate summary if not provided
            if not summary:
                summary = self._auto_summarize()
            
            # Detect dominant topic
            topic = self._detect_topic()
            
            conn.execute(
                """UPDATE conversations 
                   SET ended_at = ?, summary = ?, topic = ?, 
                       message_count = (SELECT COUNT(*) FROM messages WHERE conversation_id = ?)
                   WHERE id = ?""",
                (datetime.now().isoformat(), summary, topic,
                 self.current_conversation_id, self.current_conversation_id)
            )
            conn.commit()
            logger.info(f"📝 Conversation {self.current_conversation_id} ended — topic: {topic}")
        except Exception as e:
            logger.error(f"Failed to end conversation: {e}")
        finally:
            conn.close()
    
    # ═══════════════════════════════════════════════
    #  MESSAGE MANAGEMENT
    # ═══════════════════════════════════════════════
    
    def add_message(self, role, content, intent=None, mood=None):
        """
        Add a message to both in-memory cache AND persistent storage.
        
        Args:
            role: "user", "assistant", or "system"
            content: The message text
            intent: Classified intent (e.g., "open_app", "chat")
            mood: Detected mood (e.g., "neutral", "frustrated")
        """
        if not content or not content.strip():
            return
        
        # Add to in-memory cache (for AI context window)
        msg = {"role": role, "content": content}
        self._active_messages.append(msg)
        
        # Trim active messages if too many
        if len(self._active_messages) > self.max_active_messages * 2:
            # Keep system prompt + recent messages
            self._active_messages = self._active_messages[-(self.max_active_messages * 2):]
        
        # Persist to SQLite
        conn = get_connection()
        try:
            conn.execute(
                """INSERT INTO messages (conversation_id, role, content, timestamp, intent, mood)
                   VALUES (?, ?, ?, ?, ?, ?)""",
                (self.current_conversation_id, role, content,
                 datetime.now().isoformat(), intent, mood)
            )
            conn.commit()
        except Exception as e:
            logger.error(f"Failed to save message: {e}")
        finally:
            conn.close()
    
    def add_user_message(self, content, intent=None, mood=None):
        """Convenience method — add a user message."""
        self.add_message("user", content, intent=intent, mood=mood)
    
    def add_assistant_message(self, content):
        """Convenience method — add Jarvis's response."""
        self.add_message("assistant", content)
    
    def get_messages(self):
        """
        Get messages for AI context window.
        Returns the system prompt + recent messages.
        """
        from jarvis.core.personality import get_dynamic_system_prompt
        
        messages = [{"role": "system", "content": get_dynamic_system_prompt()}]
        
        # Add recent context from past conversations (Phase 7 upgrade)
        past_context = self._get_relevant_past_context()
        if past_context:
            messages.append({
                "role": "system",
                "content": f"[MEMORY] Here is relevant context from past conversations:\n{past_context}"
            })
        
        # Add current session messages
        messages.extend(self._active_messages)
        
        return messages
    
    def clear(self):
        """Clear the active session (does NOT delete from database)."""
        self._active_messages = []
        logger.info("🧹 Active memory cleared (database records preserved)")
    
    def get_summary(self):
        """Get a readable summary of current memory state."""
        conn = get_connection()
        try:
            total_messages = conn.execute(
                "SELECT COUNT(*) FROM messages"
            ).fetchone()[0]
            
            total_conversations = conn.execute(
                "SELECT COUNT(*) FROM conversations"
            ).fetchone()[0]
            
            return {
                "active_messages": len(self._active_messages),
                "total_messages_stored": total_messages,
                "total_conversations": total_conversations,
                "current_conversation_id": self.current_conversation_id,
            }
        except Exception as e:
            logger.error(f"Failed to get memory summary: {e}")
            return {"active_messages": len(self._active_messages)}
        finally:
            conn.close()
    
    # ═══════════════════════════════════════════════
    #  SEARCH & RETRIEVAL (The Real Power)
    # ═══════════════════════════════════════════════
    
    def search_messages(self, query, limit=10):
        """
        Search past messages by content.
        
        "Jarvis, what did I say about Python?"
        → Searches all stored messages for "Python"
        """
        conn = get_connection()
        try:
            results = conn.execute(
                """SELECT m.content, m.role, m.timestamp, c.topic
                   FROM messages m
                   JOIN conversations c ON m.conversation_id = c.id
                   WHERE m.content LIKE ?
                   ORDER BY m.timestamp DESC
                   LIMIT ?""",
                (f"%{query}%", limit)
            ).fetchall()
            
            return [dict(r) for r in results]
        except Exception as e:
            logger.error(f"Search failed: {e}")
            return []
        finally:
            conn.close()
    
    def get_recent_context(self, hours=24, limit=20):
        """
        Get recent messages from the last N hours.
        Useful for "What were we discussing?"
        """
        conn = get_connection()
        try:
            cutoff = (datetime.now() - timedelta(hours=hours)).isoformat()
            results = conn.execute(
                """SELECT role, content, timestamp
                   FROM messages
                   WHERE timestamp > ?
                   ORDER BY timestamp DESC
                   LIMIT ?""",
                (cutoff, limit)
            ).fetchall()
            
            return [dict(r) for r in results]
        except Exception as e:
            logger.error(f"Context retrieval failed: {e}")
            return []
        finally:
            conn.close()
    
    def get_conversations_by_topic(self, topic, limit=5):
        """
        Find past conversations about a specific topic.
        
        "Jarvis, show me our coding discussions."
        """
        conn = get_connection()
        try:
            results = conn.execute(
                """SELECT id, started_at, summary, topic, message_count
                   FROM conversations
                   WHERE topic LIKE ?
                   ORDER BY started_at DESC
                   LIMIT ?""",
                (f"%{topic}%", limit)
            ).fetchall()
            
            return [dict(r) for r in results]
        except Exception as e:
            logger.error(f"Topic search failed: {e}")
            return []
        finally:
            conn.close()
    
    def get_conversation_messages(self, conversation_id, limit=50):
        """Load all messages from a specific past conversation."""
        conn = get_connection()
        try:
            results = conn.execute(
                """SELECT role, content, timestamp
                   FROM messages
                   WHERE conversation_id = ?
                   ORDER BY timestamp ASC
                   LIMIT ?""",
                (conversation_id, limit)
            ).fetchall()
            
            return [dict(r) for r in results]
        except Exception as e:
            logger.error(f"Conversation load failed: {e}")
            return []
        finally:
            conn.close()
    
    def resume_conversation(self, conversation_id):
        """
        Resume a past conversation — load its messages into active context.
        
        "Jarvis, continue from where we left off."
        """
        messages = self.get_conversation_messages(conversation_id)
        if messages:
            # Load recent messages into active memory
            self._active_messages = [
                {"role": m["role"], "content": m["content"]}
                for m in messages[-(self.max_active_messages * 2):]
            ]
            self.current_conversation_id = conversation_id
            logger.info(f"🔄 Resumed conversation {conversation_id} with {len(self._active_messages)} messages")
            return True
        return False
    
    # ═══════════════════════════════════════════════
    #  INTERNAL HELPERS
    # ═══════════════════════════════════════════════
    
    def _get_relevant_past_context(self):
        """
        Build a short context string from recent past conversations.
        This gives the AI awareness of previous sessions.
        """
        conn = get_connection()
        try:
            # Get summaries from recent conversations (last 3 days)
            cutoff = (datetime.now() - timedelta(days=3)).isoformat()
            results = conn.execute(
                """SELECT summary, topic, started_at
                   FROM conversations
                   WHERE summary IS NOT NULL 
                     AND started_at > ?
                     AND id != ?
                   ORDER BY started_at DESC
                   LIMIT 3""",
                (cutoff, self.current_conversation_id)
            ).fetchall()
            
            if not results:
                return None
            
            context_parts = []
            for r in results:
                r = dict(r)
                if r.get("summary"):
                    context_parts.append(
                        f"- [{r.get('topic', 'general')}] {r['summary']}"
                    )
            
            return "\n".join(context_parts) if context_parts else None
        except Exception as e:
            logger.error(f"Past context retrieval failed: {e}")
            return None
        finally:
            conn.close()
    
    def _auto_summarize(self):
        """Auto-generate a summary of the current conversation."""
        if not self._active_messages:
            return None
        
        # Simple summary: first user message + message count
        user_msgs = [m["content"] for m in self._active_messages if m["role"] == "user"]
        if not user_msgs:
            return None
        
        first_topic = user_msgs[0][:100]  # First 100 chars of first message
        return f"Discussion about: {first_topic}... ({len(user_msgs)} exchanges)"
    
    def _detect_topic(self):
        """Detect the dominant topic of the conversation using keyword matching."""
        all_text = " ".join(
            m["content"].lower() for m in self._active_messages if m["role"] == "user"
        )
        
        # Topic keywords (expandable)
        topic_keywords = {
            "coding": ["code", "python", "javascript", "function", "error", "bug", "program", "developer", "api", "database", "git"],
            "study": ["study", "learn", "exam", "assignment", "university", "course", "math", "science", "homework"],
            "system": ["open", "close", "volume", "brightness", "screenshot", "app", "file", "folder", "install"],
            "personal": ["feel", "mood", "tired", "happy", "sad", "bored", "motivation", "life", "friend"],
            "creative": ["idea", "design", "write", "story", "create", "build", "project", "plan"],
            "research": ["what is", "how does", "explain", "tell me about", "define", "meaning"],
        }
        
        scores = {}
        for topic, keywords in topic_keywords.items():
            score = sum(1 for kw in keywords if kw in all_text)
            if score > 0:
                scores[topic] = score
        
        if scores:
            return max(scores, key=scores.get)
        return "general"


# ═══════════════════════════════════════════════
#  GLOBAL INSTANCE (replaces the old memory object)
# ═══════════════════════════════════════════════

persistent_memory = PersistentMemory()
