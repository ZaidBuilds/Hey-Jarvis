import sys
from unittest.mock import MagicMock

# Mock out heavy dependencies that might not exist or need GUI
sys.modules['pyautogui'] = MagicMock()
sys.modules['pyttsx3'] = MagicMock()
sys.modules['speech_recognition'] = MagicMock()

# Mock eel so eel.expose just returns the function unchanged
mock_eel = MagicMock()
def expose_mock(func):
    return func
mock_eel.expose = expose_mock
sys.modules['eel'] = mock_eel

sys.modules['playsound'] = MagicMock()
sys.modules['google.generativeai'] = MagicMock()
sys.modules['google'] = MagicMock()
sys.modules['pvporcupine'] = MagicMock()
sys.modules['pyaudio'] = MagicMock()
sys.modules['pywhatkit'] = MagicMock()
sys.modules['hugchat'] = MagicMock()
sys.modules['engine.config'] = MagicMock()
sys.modules['engine.config'].ASSISTANT_NAME = 'jarvis'
sys.modules['engine.config'].LLM_KEY = 'dummy'

# Since features imports markdown2 and bs4 through helper, mock them if needed
sys.modules['markdown2'] = MagicMock()
sys.modules['bs4'] = MagicMock()

# Instead of actual database which may not exist or be accessible easily
import sqlite3
mock_conn = MagicMock()
mock_cursor = MagicMock()
mock_conn.cursor.return_value = mock_cursor

# We want cursor.execute to raise Exception on a certain query
def mock_execute(*args, **kwargs):
    raise Exception("Simulated DB Error")

mock_cursor.execute.side_effect = mock_execute

# Replace sqlite3.connect with our mock
original_connect = sqlite3.connect
sqlite3.connect = MagicMock(return_value=mock_conn)

try:
    import engine.features as features
    import engine.command as command

    # Let's test personalInfo inside features which will hit the exception block
    print("Testing features.personalInfo...")
    features.personalInfo() # Should print "no data" and not crash

    # Let's test command exception block
    print("Testing command.allCommands...")
    # Instead of throwing exception in takecommand, we throw it in features.geminai
    # to trigger the exception block inside allCommands.
    def throw_exception(*args, **kwargs):
        raise Exception("Simulated error in geminai")

    features.geminai = throw_exception
    command.takecommand = MagicMock(return_value="do something random")

    try:
        command.allCommands(message=1) # Should hit the except block and print "error"
        print("Exception handled correctly inside allCommands.")
    except Exception as e:
        print(f"FAIL: Exception was not handled inside allCommands: {e}")
        sys.exit(1)

    # Let's test KeyboardInterrupt explicitly to see if it escapes
    print("Testing KeyboardInterrupt propagation...")
    def throw_interrupt(*args, **kwargs):
        raise KeyboardInterrupt("Simulated Ctrl+C")

    features.geminai = throw_interrupt
    try:
        command.allCommands(message=1)
        print("FAIL: KeyboardInterrupt was swallowed!")
        sys.exit(1)
    except KeyboardInterrupt:
        print("SUCCESS: KeyboardInterrupt propagated correctly.")

except Exception as e:
    print("Test script failed:", e)
    sys.exit(1)

print("All verifications passed!")
