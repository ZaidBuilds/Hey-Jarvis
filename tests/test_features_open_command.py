
import sys
import unittest
from unittest.mock import MagicMock, patch

# Mock modules before importing engine.features
sys.modules['playsound'] = MagicMock()
sys.modules['eel'] = MagicMock()
sys.modules['pyautogui'] = MagicMock()
sys.modules['pywhatkit'] = MagicMock()
sys.modules['pvporcupine'] = MagicMock()
sys.modules['hugchat'] = MagicMock()

# Mock engine.command and engine.config
mock_command = MagicMock()
sys.modules['engine.command'] = mock_command
mock_config = MagicMock()
mock_config.ASSISTANT_NAME = "Jarvis"
mock_config.LLM_KEY = "test_key"
sys.modules['engine.config'] = mock_config

# Mock engine.helper
sys.modules['engine.helper'] = MagicMock()

# Mock google.generativeai
sys.modules['google'] = MagicMock()
sys.modules['google.generativeai'] = MagicMock()

# Mock sqlite3
mock_sqlite = MagicMock()
sys.modules['sqlite3'] = mock_sqlite
# Define Error as a subclass of Exception so it can be caught
class MockSqliteError(Exception): pass
mock_sqlite.Error = MockSqliteError
mock_con = MagicMock()
mock_cursor = MagicMock()
mock_sqlite.connect.return_value = mock_con
mock_con.cursor.return_value = mock_cursor

import engine.features

class TestOpenCommand(unittest.TestCase):
    def setUp(self):
        # Reset mocks
        mock_cursor.reset_mock()
        mock_cursor.fetchall.side_effect = None
        mock_cursor.execute.side_effect = None
        mock_command.speak.reset_mock()

        # Patch os and webbrowser inside engine.features
        self.os_patcher = patch('engine.features.os')
        self.mock_os = self.os_patcher.start()

        self.webbrowser_patcher = patch('engine.features.webbrowser')
        self.mock_webbrowser = self.webbrowser_patcher.start()

    def tearDown(self):
        self.os_patcher.stop()
        self.webbrowser_patcher.stop()

    def test_open_command_sys_found(self):
        # Setup DB to return a path
        mock_cursor.fetchall.return_value = [("C:\\Program Files\\App\\app.exe",)]

        engine.features.openCommand("open app")

        # Expect double space because query is " app"
        mock_command.speak.assert_any_call("Opening  app")
        self.mock_os.startfile.assert_called_with("C:\\Program Files\\App\\app.exe")

    def test_open_command_web_found(self):
        # Setup DB to return empty for sys_command, then a url for web_command
        mock_cursor.fetchall.side_effect = [[], [("https://example.com",)]]

        engine.features.openCommand("open website")

        mock_command.speak.assert_any_call("Opening  website")
        self.mock_webbrowser.open.assert_called_with("https://example.com")

    def test_open_command_fallback_system(self):
        # Setup DB to return empty for both
        mock_cursor.fetchall.side_effect = [[], []]

        engine.features.openCommand("open notepad")

        mock_command.speak.assert_any_call("Opening  notepad")

        # Expect os.startfile instead of os.system
        # And expecting using app_name ("notepad") or stripped query.
        # Current code uses os.system('start '+query). I will change to os.startfile(query.strip())
        self.mock_os.startfile.assert_called_with("notepad")

    def test_open_command_exception_handling_not_found(self):
        # Simulate FileNotFoundError in fallback
        mock_cursor.fetchall.side_effect = [[], []]
        self.mock_os.startfile.side_effect = FileNotFoundError("Not found")

        engine.features.openCommand("open unknown")

        mock_command.speak.assert_any_call("not found")

    def test_open_command_generic_exception(self):
        # Simulate generic exception in fallback or elsewhere
        # e.g. os.startfile raises PermissionError
        mock_cursor.fetchall.side_effect = [[], []]
        self.mock_os.startfile.side_effect = PermissionError("Access denied")

        engine.features.openCommand("open restricted")

        # Expect generic error message
        mock_command.speak.assert_any_call("some thing went wrong")

    def test_open_command_db_error(self):
        # Simulate DB error
        mock_cursor.execute.side_effect = mock_sqlite.Error("DB broken")

        engine.features.openCommand("open app")

        mock_command.speak.assert_any_call("some thing went wrong")

if __name__ == '__main__':
    unittest.main()
