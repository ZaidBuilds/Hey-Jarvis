"""
==========================================================================
  JARVIS LOGGING SYSTEM
  ────────────────────
  This module provides comprehensive logging for Jarvis.
  
  WHAT IT LOGS:
  ────────────
  - All user commands
  - All AI responses
  - System actions (volume, brightness, app launches, etc.)
  - Errors and exceptions
  - Performance metrics (response times)
  - Wake word detections
  
  LOG LEVELS:
  ───────────
  - DEBUG: Detailed diagnostic info
  - INFO: General information (commands, responses)
  - WARNING: Something unexpected but handled
  - ERROR: Errors that don't crash the system
  - CRITICAL: System-breaking errors
  
  LOG FILES:
  ──────────
  - jarvis.log: All logs (rotated daily)
  - jarvis_commands.log: Only user commands and responses
  - jarvis_errors.log: Only errors and exceptions
  
  WHY LOGGING?
  ────────────
  - Debug issues ("Why didn't Jarvis understand me?")
  - Track usage patterns
  - Monitor system health
  - Improve AI responses over time
  - Security audit trail
==========================================================================
"""

import os
import logging
import datetime
from logging.handlers import RotatingFileHandler

# ─────────────────────────────────────────────
#  CONFIGURATION
# ─────────────────────────────────────────────
LOG_DIR = "logs"
LOG_FILE = os.path.join(LOG_DIR, "system.log")
COMMANDS_LOG = os.path.join(LOG_DIR, "commands.log")
ERRORS_LOG = os.path.join(LOG_DIR, "errors.log")
LEGACY_SYSTEM_LOG = os.path.join(LOG_DIR, "jarvis.log")
LEGACY_COMMANDS_LOG = os.path.join(LOG_DIR, "jarvis_commands.log")
LEGACY_ERRORS_LOG = os.path.join(LOG_DIR, "jarvis_errors.log")

# Create logs directory if it doesn't exist
os.makedirs(LOG_DIR, exist_ok=True)

# ─────────────────────────────────────────────
#  SETUP LOGGERS
# ─────────────────────────────────────────────
def setup_logger():
    """
    Configure the main logger with file and console handlers.
    
    This creates:
    - A main logger that writes to jarvis.log
    - A commands logger for user interactions
    - An errors logger for exceptions
    """
    # Main logger
    logger = logging.getLogger("jarvis")
    logger.setLevel(logging.DEBUG)
    
    # Prevent duplicate logs
    if logger.handlers:
        return logger
    
    # Format for log messages
    formatter = logging.Formatter(
        '%(asctime)s | %(levelname)-8s | %(name)s | %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    
    def _rotating_handler(path, level, backup_count):
        handler = RotatingFileHandler(
            path,
            maxBytes=10 * 1024 * 1024,
            backupCount=backup_count,
            encoding='utf-8'
        )
        handler.setLevel(level)
        handler.setFormatter(formatter)
        return handler

    # File handler (rotating, max 10MB, keep 5 backups)
    file_handler = _rotating_handler(LOG_FILE, logging.DEBUG, 5)

    # Console handler (only INFO and above)
    console_handler = logging.StreamHandler()
    console_handler.setLevel(logging.INFO)
    console_handler.setFormatter(formatter)

    logger.addHandler(file_handler)
    logger.addHandler(_rotating_handler(LEGACY_SYSTEM_LOG, logging.DEBUG, 5))
    logger.addHandler(console_handler)

    # Commands logger (separate file for user interactions)
    commands_logger = logging.getLogger("jarvis.commands")
    commands_logger.setLevel(logging.INFO)
    
    if not commands_logger.handlers:
        commands_logger.addHandler(_rotating_handler(COMMANDS_LOG, logging.INFO, 5))
        commands_logger.addHandler(_rotating_handler(LEGACY_COMMANDS_LOG, logging.INFO, 5))
    
    # Errors logger (separate file for errors only)
    errors_logger = logging.getLogger("jarvis.errors")
    errors_logger.setLevel(logging.ERROR)
    
    if not errors_logger.handlers:
        errors_logger.addHandler(_rotating_handler(ERRORS_LOG, logging.ERROR, 10))
        errors_logger.addHandler(_rotating_handler(LEGACY_ERRORS_LOG, logging.ERROR, 10))
    
    logger.info("=" * 60)
    logger.info("JARVIS LOGGING SYSTEM INITIALIZED")
    logger.info("=" * 60)
    
    return logger


# ─────────────────────────────────────────────
#  LOGGING FUNCTIONS
# ─────────────────────────────────────────────
def log_command(
    user_query,
    response=None,
    action=None,
    duration_ms=None,
    success=True,
    source="unknown",
    client_id=None,
    client_host=None,
    error=None,
    approval_required=False,
    approval_status="not_required",
):
    """
    Log a user command and Jarvis's response.
    
    Args:
        user_query (str): What the user said/typed
        response (str): Jarvis's response (optional)
        action (str): Action taken (e.g., "volume_up", "ai_chat")
        duration_ms (float): How long it took (milliseconds)
    """
    logger = logging.getLogger("jarvis.commands")
    
    log_msg = f"USER: {user_query}"
    if action:
        log_msg += f" | ACTION: {action}"
    if source:
        log_msg += f" | SOURCE: {source}"
    if duration_ms:
        log_msg += f" | DURATION: {duration_ms:.0f}ms"
    if not success:
        log_msg += " | STATUS: failed"
    if approval_status and approval_status != "not_required":
        log_msg += f" | APPROVAL: {approval_status}"
    if response:
        log_msg += f" | RESPONSE: {response[:100]}"  # First 100 chars
    if error:
        log_msg += f" | ERROR: {str(error)[:120]}"
    
    logger.info(log_msg)
    
    # Phase 7: Track analytics inside user profile database
    from jarvis.core.user_profile import user_profile
    try:
        user_profile.track_command(
            action=action or "unknown",
            query=user_query,
            duration_ms=int(duration_ms) if duration_ms else 0,
            success=bool(success),
            result=response,
            source=source or "unknown",
            client_id=client_id,
            client_host=client_host,
            error=error,
            approval_required=approval_required,
            approval_status=approval_status or "not_required",
        )
    except Exception as e:
        logger.error(f"Failed to track analytics: {e}")


def log_error(error_msg, exception=None):
    """
    Log an error with optional exception details.
    
    Args:
        error_msg (str): Error description
        exception (Exception): The exception object (optional)
    """
    logger = logging.getLogger("jarvis.errors")
    
    if exception:
        import traceback
        logger.error(f"{error_msg}\n{traceback.format_exc()}")
    else:
        logger.error(error_msg)


def log_system_action(action, details=None):
    """
    Log a system action (volume change, app launch, etc.).
    
    Args:
        action (str): Action name (e.g., "volume_up", "open_app")
        details (dict): Additional details (optional)
    """
    logger = logging.getLogger("jarvis")
    
    msg = f"SYSTEM ACTION: {action}"
    if details:
        msg += f" | {details}"
    
    logger.info(msg)


def log_ai_request(model, query, response_time_ms=None):
    """
    Log an AI request to Ollama/Groq/Gemini.
    
    Args:
        model (str): Model name (e.g., "qwen2.5-coder:1.5b")
        query (str): User query
        response_time_ms (float): Response time in milliseconds
    """
    logger = logging.getLogger("jarvis")
    
    msg = f"AI REQUEST | MODEL: {model} | QUERY: {query[:100]}"
    if response_time_ms:
        msg += f" | TIME: {response_time_ms:.0f}ms"
    
    logger.debug(msg)


def log_wake_word_detected():
    """Log when wake word is detected."""
    logger = logging.getLogger("jarvis")
    logger.info("🔔 WAKE WORD DETECTED")


def log_performance(operation, duration_ms):
    """
    Log performance metrics.
    
    Args:
        operation (str): Operation name (e.g., "intent_classification")
        duration_ms (float): Duration in milliseconds
    """
    logger = logging.getLogger("jarvis")
    logger.debug(f"PERFORMANCE | {operation}: {duration_ms:.0f}ms")


# ─────────────────────────────────────────────
#  CONTEXT MANAGER FOR TIMING
# ─────────────────────────────────────────────
class PerformanceTimer:
    """
    Context manager to measure and log execution time.
    
    USAGE:
    ──────
    with PerformanceTimer("intent_classification"):
        result = classify_intent(query)
    """
    
    def __init__(self, operation_name):
        self.operation_name = operation_name
        self.start_time = None
    
    def __enter__(self):
        import time
        self.start_time = time.time()
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        import time
        duration_ms = (time.time() - self.start_time) * 1000
        log_performance(self.operation_name, duration_ms)


# ─────────────────────────────────────────────
#  INITIALIZE
# ─────────────────────────────────────────────
logger = setup_logger()

# ─────────────────────────────────────────────
#  TEST
# ─────────────────────────────────────────────
if __name__ == "__main__":
    print("🧪 Testing Logging System...\n")
    
    log_command("Hello Jarvis", response="Hello Sir", action="greeting", duration_ms=50)
    log_system_action("volume_up", {"level": 80})
    log_ai_request("qwen2.5-coder:1.5b", "What is Python?", response_time_ms=1200)
    log_wake_word_detected()
    
    with PerformanceTimer("test_operation"):
        import time
        time.sleep(0.1)
    
    log_error("Test error", exception=ValueError("Test exception"))
    
    print("\n✅ Logging test complete!")
    print(f"📁 Check logs in: {LOG_DIR}/")
