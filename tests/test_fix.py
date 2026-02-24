import sys
import os
import unittest
from unittest.mock import MagicMock, patch

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

# Mock dependencies before import
sys.modules['playsound'] = MagicMock()
sys.modules['eel'] = MagicMock()
sys.modules['pyautogui'] = MagicMock()
sys.modules['pywhatkit'] = MagicMock()
sys.modules['hugchat'] = MagicMock()
sys.modules['pvporcupine'] = MagicMock()
sys.modules['pyaudio'] = MagicMock()
sys.modules['google'] = MagicMock()
sys.modules['google.generativeai'] = MagicMock()
sys.modules['engine.command'] = MagicMock()
sys.modules['engine.helper'] = MagicMock()

config_mock = MagicMock()
config_mock.ASSISTANT_NAME = "Jarvis"
config_mock.LLM_KEY = "fake_key"
sys.modules['engine.config'] = config_mock

sqlite3_mock = MagicMock()
sys.modules['sqlite3'] = sqlite3_mock

class TestOpenCommandFix(unittest.TestCase):
    @patch('os.system')
    @patch('os.startfile', create=True)
    @patch('webbrowser.open')
    def test_open_command_uses_startfile(self, mock_webbrowser, mock_startfile, mock_system):
        # Setup mock DB
        mock_con = MagicMock()
        mock_cursor = MagicMock()
        sqlite3_mock.connect.return_value = mock_con
        mock_con.cursor.return_value = mock_cursor
        mock_cursor.fetchall.return_value = [] # Empty results to trigger fallback

        # Import engine.features
        import engine.features

        query = "calc & notepad"
        # Function logic strips ASSISTANT_NAME ("Jarvis") and "open"
        # So "open calc & notepad" -> "calc & notepad"

        engine.features.openCommand(query)

        # Verify os.system is NOT called
        mock_system.assert_not_called()

        # Verify os.startfile IS called with the sanitized query
        # Since openCommand uses `query.strip()` as app_name, and if DB fails, it uses `query`
        # But `query` is modified in place? No, `query.lower()` returns a new string but it's not assigned back.
        # Wait, `query.lower()` result is discarded in the code!
        # `query = query.replace(ASSISTANT_NAME, "")`
        # `query = query.replace("open", "")`
        # `query.lower()` -> Result discarded.
        # `app_name = query.strip()`
        # So `app_name` preserves case if `ASSISTANT_NAME` removal didn't affect it.
        # But `query` passed to `speak` and `os.startfile` is the one after replace.

        # Let's check `openCommand` logic again
        # query = query.replace(ASSISTANT_NAME, "")
        # query = query.replace("open", "")
        # query.lower() # No effect
        # app_name = query.strip()
        # ...
        # os.startfile(query) -> query is the one with replacements but original case (mostly)

        # In my test query "calc & notepad".
        # If ASSISTANT_NAME="Jarvis", query becomes "calc & notepad".
        # So expect "calc & notepad".

        # Note: `query` variable in `openCommand` might have leading/trailing spaces because `replace` doesn't strip.
        # But `app_name` is stripped.
        # The `os.startfile(query)` uses `query`.

        # Let's allow flexible matching or match exact string based on replace logic.
        # "calc & notepad" -> "calc & notepad"

        mock_startfile.assert_called_with("calc & notepad")

if __name__ == '__main__':
    unittest.main()
