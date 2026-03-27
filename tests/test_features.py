import unittest
from unittest.mock import MagicMock, patch
import sys
import os

# Create mocks for dependencies
mock_eel = MagicMock()
# eel.expose is used as a decorator, so it should return the function it decorates
mock_eel.expose.side_effect = lambda f: f

mock_playsound = MagicMock()
mock_pyautogui = MagicMock()
mock_pywhatkit = MagicMock()
mock_pvporcupine = MagicMock()
mock_hugchat = MagicMock()
mock_google = MagicMock()
mock_genai = MagicMock()
mock_google.generativeai = mock_genai

mock_pyttsx3 = MagicMock()
mock_sr = MagicMock()

# Mock sqlite3 before importing engine.features
mock_sqlite = MagicMock()
mock_con = MagicMock()
mock_cursor = MagicMock()
mock_con.cursor.return_value = mock_cursor
mock_sqlite.connect.return_value = mock_con

# Apply mocks to sys.modules
sys.modules['eel'] = mock_eel
sys.modules['playsound'] = mock_playsound
sys.modules['pyaudio'] = MagicMock()
sys.modules['pyautogui'] = mock_pyautogui
sys.modules['pywhatkit'] = mock_pywhatkit
sys.modules['pvporcupine'] = mock_pvporcupine
sys.modules['hugchat'] = mock_hugchat
sys.modules['google'] = mock_google
sys.modules['google.generativeai'] = mock_genai
sys.modules['pyttsx3'] = mock_pyttsx3
sys.modules['speech_recognition'] = mock_sr
sys.modules['sqlite3'] = mock_sqlite

# Mock engine.command to avoid side effects
mock_command = MagicMock()
sys.modules['engine.command'] = mock_command
# We also need to ensure 'from engine.command import speak' works
# However, since we are patching sys.modules['engine.command'], importing from it should work if we set attributes
# But 'from X import Y' imports X then gets Y.
mock_command.speak = MagicMock()

# Mock engine.config
mock_config = MagicMock()
mock_config.ASSISTANT_NAME = "jarvis"
mock_config.LLM_KEY = "test_key"
sys.modules['engine.config'] = mock_config

# Mock engine.helper
mock_helper = MagicMock()
mock_helper.extract_yt_term = MagicMock()
mock_helper.markdown_to_text = MagicMock()
mock_helper.remove_words = MagicMock()
sys.modules['engine.helper'] = mock_helper

# Now we can safely import engine.features
# We need to make sure engine.features uses our mocked sqlite connection
# verify that con and cursor in engine.features are our mocks

try:
    from engine import features
except ImportError as e:
    # In case of import error, fail the tests
    print(f"Import failed: {e}")
    features = None

class TestFeatures(unittest.TestCase):
    def setUp(self):
        # Reset mocks before each test
        mock_cursor.reset_mock()
        mock_con.reset_mock()

    def test_add_web_command_success(self):
        """Test adding a web command successfully."""
        if features is None:
            self.fail("Could not import engine.features")

        # Test data
        key = "google"
        value = "https://www.google.com"

        # Call the function
        features.addWebCommand(key, value)

        # Verify cursor.execute was called with correct SQL
        mock_cursor.execute.assert_called_once()
        args, _ = mock_cursor.execute.call_args
        sql = args[0]
        params = args[1]

        self.assertIn("INSERT INTO web_command", sql)
        self.assertEqual(params, (None, key, value))

        # Verify commit was called
        mock_con.commit.assert_called_once()

if __name__ == '__main__':
    unittest.main()
