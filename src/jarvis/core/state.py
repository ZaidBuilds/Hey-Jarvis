"""
Shared state for Jarvis to prevent race conditions and loops.
"""
is_speaking = False
is_listening = False
owner_authenticated = False
security_active = False
