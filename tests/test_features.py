import unittest
from unittest.mock import MagicMock, patch
import sys
import os

class TestFeatures(unittest.TestCase):
    def setUp(self):
        # Create mocks for dependencies
        self.mock_db = MagicMock()
        self.mock_con = MagicMock()
        self.mock_cursor = MagicMock()

        # Setup engine.db mock attributes
        self.mock_db.con = self.mock_con
        self.mock_db.cursor = self.mock_cursor

        # Mock config
        self.mock_config = MagicMock()
        self.mock_config.ASSISTANT_NAME = "jarvis"
        self.mock_config.LLM_KEY = "test_key"
        self.mock_config.DB_NAME = "jarvis.db"

        # Mock helper
        self.mock_helper = MagicMock()
        self.mock_helper.remove_words.side_effect = lambda q, w: q # Simple pass-through

        # Patch sys.modules
        self.patcher = patch.dict('sys.modules', {
            'engine.db': self.mock_db,
            'engine.config': self.mock_config,
            'engine.helper': self.mock_helper,
            'engine.command': MagicMock(),
            'playsound': MagicMock(),
            'eel': MagicMock(),
            'pyaudio': MagicMock(),
            'pyautogui': MagicMock(),
            'pywhatkit': MagicMock(),
            'pvporcupine': MagicMock(),
            'hugchat': MagicMock(),
            'hugchat.hugchat': MagicMock(),
            'google': MagicMock(),
            'google.generativeai': MagicMock(),
            'webbrowser': MagicMock(),
            'subprocess': MagicMock(),
            'sqlite3': MagicMock(),
        })
        self.patcher.start()

        # Ensure engine.features is not in sys.modules so it re-imports with mocks
        if 'engine.features' in sys.modules:
            del sys.modules['engine.features']

        # Import the module under test
        import engine.features
        self.features = engine.features

        # Mock os.startfile safely
        self.features.os.startfile = MagicMock()
        self.features.os.system = MagicMock()


    def tearDown(self):
        self.patcher.stop()

    def test_openCommand_sys_command(self):
        """Test openCommand with a system command found in DB."""
        # Setup mock cursor to return a result
        self.mock_cursor.fetchall.return_value = [('C:\\path\\to\\app.exe',)]

        # Call function
        # ASSISTANT_NAME is 'jarvis', replace logic: query.replace("jarvis", "").replace("open", "")
        self.features.openCommand("jarvis open calculator")

        # Check if cursor executed expected query
        # "jarvis open calculator" -> "calculator"
        self.mock_cursor.execute.assert_called()
        args = self.mock_cursor.execute.call_args[0]
        self.assertIn('SELECT path FROM sys_command', args[0])
        self.assertIn('calculator', args[1])

        # Verify os.startfile was called
        self.features.os.startfile.assert_called_with('C:\\path\\to\\app.exe')

    def test_openCommand_web_command(self):
        """Test openCommand with a web command found in DB."""
        # First fetchall returns empty (sys_command), second returns result (web_command)
        self.mock_cursor.fetchall.side_effect = [[], [('https://youtube.com',)]]

        self.features.openCommand("open youtube")

        # Verify webbrowser.open called
        sys.modules['webbrowser'].open.assert_called_with('https://youtube.com')

if __name__ == '__main__':
    unittest.main()
