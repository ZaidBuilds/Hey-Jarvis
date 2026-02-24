import sys
import unittest
from unittest.mock import MagicMock, call

# Configure eel mock to return the function when used as decorator
mock_eel = MagicMock()
def expose_side_effect(func):
    return func
mock_eel.expose.side_effect = expose_side_effect
sys.modules['eel'] = mock_eel

# Mock all other dependencies before importing engine.features
sys.modules['sqlite3'] = MagicMock()
# sys.modules['eel'] is already set
sys.modules['playsound'] = MagicMock()
sys.modules['pyaudio'] = MagicMock()
sys.modules['pyautogui'] = MagicMock()
sys.modules['pywhatkit'] = MagicMock()
sys.modules['hugchat'] = MagicMock()
sys.modules['pvporcupine'] = MagicMock()
sys.modules['pyttsx3'] = MagicMock()
sys.modules['speech_recognition'] = MagicMock()
sys.modules['webbrowser'] = MagicMock()
sys.modules['subprocess'] = MagicMock()
sys.modules['markdown2'] = MagicMock()
sys.modules['bs4'] = MagicMock()

# Mock google.generativeai
mock_google = MagicMock()
mock_genai = MagicMock()
mock_google.generativeai = mock_genai
sys.modules['google'] = mock_google
sys.modules['google.generativeai'] = mock_genai

# Add root to sys.path so we can import engine
import os
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from engine import features

class TestAddWebCommand(unittest.TestCase):
    def setUp(self):
        # Reset mocks before each test
        features.cursor.reset_mock()
        features.con.reset_mock()

    def test_add_web_command_success(self):
        """Test adding a web command successfully."""
        key = "google"
        value = "https://www.google.com"

        features.addWebCommand(key, value)

        # Verify execute was called with correct SQL and params
        features.cursor.execute.assert_called_once_with(
            '''INSERT INTO web_command VALUES (?, ?, ?)''',
            (None, key, value)
        )

        # Verify commit was called
        features.con.commit.assert_called_once()

    def test_add_web_command_empty_values(self):
        """Test adding a web command with empty strings."""
        key = ""
        value = ""

        features.addWebCommand(key, value)

        features.cursor.execute.assert_called_once_with(
            '''INSERT INTO web_command VALUES (?, ?, ?)''',
            (None, key, value)
        )
        features.con.commit.assert_called_once()

    def test_add_web_command_special_chars(self):
        """Test adding a web command with special characters."""
        key = "test key!"
        value = "https://example.com/?q=test&val=1"

        features.addWebCommand(key, value)

        features.cursor.execute.assert_called_once_with(
            '''INSERT INTO web_command VALUES (?, ?, ?)''',
            (None, key, value)
        )
        features.con.commit.assert_called_once()

if __name__ == '__main__':
    unittest.main()
