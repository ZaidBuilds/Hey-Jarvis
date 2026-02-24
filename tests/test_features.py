import unittest
from unittest.mock import MagicMock, patch
import sys
import os

# Create mocks for modules that might be missing or have side effects
sys.modules['playsound'] = MagicMock()
sys.modules['eel'] = MagicMock()
sys.modules['pyautogui'] = MagicMock()
sys.modules['pywhatkit'] = MagicMock()
sys.modules['hugchat'] = MagicMock()
sys.modules['pyaudio'] = MagicMock()
sys.modules['pvporcupine'] = MagicMock()
sys.modules['markdown2'] = MagicMock()
sys.modules['bs4'] = MagicMock()
sys.modules['google'] = MagicMock()
sys.modules['google.generativeai'] = MagicMock()


# engine.command and engine.config need to be importable or mocked
sys.modules['engine.command'] = MagicMock()
sys.modules['engine.config'] = MagicMock()
sys.modules['engine.config'].ASSISTANT_NAME = "jarvis"

# Now import sqlite3 to patch it
import sqlite3

class TestOpenCommand(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        # We need to patch sqlite3.connect BEFORE importing engine.features
        # because the connection is made at module level.
        cls.sqlite_patcher = patch('sqlite3.connect')
        cls.mock_connect = cls.sqlite_patcher.start()
        cls.mock_con = MagicMock()
        cls.mock_cursor = MagicMock()
        cls.mock_connect.return_value = cls.mock_con
        cls.mock_con.cursor.return_value = cls.mock_cursor

        # Now we can import the module
        from engine import features
        cls.features = features

    @classmethod
    def tearDownClass(cls):
        cls.sqlite_patcher.stop()

    def setUp(self):
        # Reset the mock cursor before each test
        self.mock_cursor.reset_mock()
        self.mock_cursor.execute.side_effect = None
        self.mock_cursor.fetchall.side_effect = None
        self.mock_cursor.fetchall.return_value = []

        # Patch speak
        self.speak_patcher = patch('engine.features.speak')
        self.mock_speak = self.speak_patcher.start()

        # Patch os.startfile, webbrowser.open, os.system
        self.startfile_patcher = patch('os.startfile', create=True)
        self.mock_startfile = self.startfile_patcher.start()

        self.webbrowser_patcher = patch('webbrowser.open')
        self.mock_webbrowser = self.webbrowser_patcher.start()

        self.system_patcher = patch('os.system')
        self.mock_system = self.system_patcher.start()

    def tearDown(self):
        self.speak_patcher.stop()
        self.startfile_patcher.stop()
        self.webbrowser_patcher.stop()
        self.system_patcher.stop()

    def test_open_sys_command(self):
        # Setup DB result for sys_command
        self.mock_cursor.fetchall.return_value = [['C:\\Windows\\System32\\notepad.exe']]

        self.features.openCommand("open notepad")

        # Verify query to DB
        self.mock_cursor.execute.assert_called()
        args, _ = self.mock_cursor.execute.call_args
        self.assertIn('SELECT path FROM sys_command', args[0])
        self.assertIn('notepad', args[1])

        # Verify action
        self.mock_speak.assert_called_with("Opening  notepad")
        self.mock_startfile.assert_called_with('C:\\Windows\\System32\\notepad.exe')

    def test_open_web_command(self):
        # Setup DB result: empty for sys_command, found for web_command
        self.mock_cursor.fetchall.side_effect = [[], [['https://google.com']]]

        self.features.openCommand("open google")

        # Verify calls
        # 1st call for sys_command
        # 2nd call for web_command
        self.assertEqual(self.mock_cursor.execute.call_count, 2)

        # Verify action
        self.mock_webbrowser.assert_called_with('https://google.com')
        self.mock_speak.assert_called_with("Opening  google")

    def test_fallback_command(self):
        # Setup DB result: empty for both
        self.mock_cursor.fetchall.side_effect = [[], []]

        self.features.openCommand("open randomthing")

        # Verify action
        self.mock_system.assert_called_with('start  randomthing')
        self.mock_speak.assert_called_with("Opening  randomthing")

    def test_fallback_exception(self):
        # Setup DB result: empty for both
        self.mock_cursor.fetchall.side_effect = [[], []]

        # Make os.system raise exception
        self.mock_system.side_effect = Exception("error")

        self.features.openCommand("open broken")

        self.mock_speak.assert_any_call("not found")

    def test_general_exception(self):
        # Make cursor raise exception
        self.mock_cursor.execute.side_effect = Exception("DB Error")

        self.features.openCommand("open anything")

        self.mock_speak.assert_called_with("some thing went wrong")
