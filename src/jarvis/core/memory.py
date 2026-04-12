"""
==========================================================================
  JARVIS CONVERSATION MEMORY (PHASE 7 UPGRADE)
  ────────────────────────────────────────────
  
  This file remains for backward compatibility with older modules 
  that import `from jarvis.core.memory import memory`.
  
  It now redirects everything to the new SQLite-backed PersistentMemory.
==========================================================================
"""

from jarvis.core.persistent_memory import persistent_memory as memory

# Just in case any old module tries to instantiate ConversationMemory directly
class ConversationMemory:
    def __init__(self, *args, **kwargs):
        self._memory = memory

    def add_user_message(self, content, intent=None, mood=None):
        return self._memory.add_user_message(content, intent=intent, mood=mood)

    def add_assistant_message(self, content):
        return self._memory.add_assistant_message(content)

    def get_messages(self):
        return self._memory.get_messages()

    def clear(self):
        return self._memory.clear()

    def __getattr__(self, name):
        return getattr(self._memory, name)
