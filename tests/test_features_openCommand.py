import unittest
from unittest.mock import MagicMock, patch
import sys
import os

# Define ASSISTANT_NAME for testing purposes
ASSISTANT_NAME = "jarvis"

class TestOpenCommand(unittest.TestCase):

    def setUp(self):
        # Patch sys.modules to mock dependencies
        self.modules_patcher = patch.dict(sys.modules, {
            'playsound': MagicMock(),
            'eel': MagicMock(),
            'pyautogui': MagicMock(),
            'pywhatkit': MagicMock(),
            'pyaudio': MagicMock(),
            'pvporcupine': MagicMock(),
            'hugchat': MagicMock(),
            'hugchat.hugchat': MagicMock(),
            'engine.command': MagicMock(),
            'engine.config': MagicMock(),
            'markdown2': MagicMock(),
            'bs4': MagicMock(),
            'google': MagicMock(),
            'google.generativeai': MagicMock(),
        })
        self.modules_patcher.start()

        # Need to ensure google.generativeai is available as submodule
        sys.modules['google'].generativeai = sys.modules['google.generativeai']

        # Setup config mock
        sys.modules['engine.config'].ASSISTANT_NAME = ASSISTANT_NAME
        sys.modules['engine.config'].LLM_KEY = "test_key"

        # Setup eel.expose to return the function itself or a mock
        # This is needed because decorators run at import time
        sys.modules['eel'].expose.side_effect = lambda f: f

        # Setup sqlite3 mock
        self.sqlite3_patcher = patch('sqlite3.connect')
        self.mock_connect = self.sqlite3_patcher.start()
        self.mock_con = MagicMock()
        self.mock_cursor = MagicMock()
        self.mock_connect.return_value = self.mock_con
        self.mock_con.cursor.return_value = self.mock_cursor

        # Patch webbrowser
        self.webbrowser_patcher = patch('webbrowser.open')
        self.mock_webbrowser = self.webbrowser_patcher.start()

        # Patch os.startfile and os.system
        self.startfile_patcher = patch('os.startfile', create=True)
        self.mock_startfile = self.startfile_patcher.start()

        self.system_patcher = patch('os.system')
        self.mock_system = self.system_patcher.start()

        # Import/reload engine.features
        if 'engine.features' in sys.modules:
            del sys.modules['engine.features']

        import engine.features
        self.features = engine.features

        # Mock speak
        self.mock_speak = sys.modules['engine.command'].speak

    def tearDown(self):
        self.modules_patcher.stop()
        self.sqlite3_patcher.stop()
        self.webbrowser_patcher.stop()
        self.startfile_patcher.stop()
        self.system_patcher.stop()

    def test_open_sys_command(self):
        # Setup DB: first call for sys_command returns a path
        self.mock_cursor.fetchall.side_effect = [[('C:\\path\\to\\app.exe',)]]

        query = "open notepad"
        self.features.openCommand(query)

        # Verify
        self.mock_cursor.execute.assert_called_with(
            'SELECT path FROM sys_command WHERE name IN (?)', ('notepad',)
        )
        self.mock_speak.assert_called()
        self.mock_startfile.assert_called_with('C:\\path\\to\\app.exe')

    def test_open_web_command(self):
        # Setup DB: first call empty (sys), second call url (web)
        self.mock_cursor.fetchall.side_effect = [[], [('https://google.com',)]]

        query = "open google"
        self.features.openCommand(query)

        self.mock_cursor.execute.assert_any_call(
            'SELECT url FROM web_command WHERE name IN (?)', ('google',)
        )
        self.mock_webbrowser.assert_called_with('https://google.com')
        self.mock_startfile.assert_not_called()

    def test_open_not_found(self):
        # Setup DB: both empty
        self.mock_cursor.fetchall.side_effect = [[], []]

        query = "open unknown"
        self.features.openCommand(query)

        self.mock_system.assert_called_with('start  unknown')

    def test_exception_handling(self):
        self.mock_cursor.execute.side_effect = Exception("DB fail")

        self.features.openCommand("open fail")

        self.mock_speak.assert_called_with("some thing went wrong")

if __name__ == '__main__':
    unittest.main()
