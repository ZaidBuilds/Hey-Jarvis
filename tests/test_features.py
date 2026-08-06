import unittest
import sys
import importlib
from unittest.mock import MagicMock, patch

class TestFeatures(unittest.TestCase):
    def setUp(self):
        # Create mocks for dependencies
        self.mock_eel = MagicMock()
        self.mock_eel.expose = lambda f: f

        self.mock_playsound = MagicMock()
        self.mock_pyautogui = MagicMock()
        self.mock_command = MagicMock()
        self.mock_config = MagicMock()
        self.mock_pywhatkit = MagicMock()
        self.mock_pvporcupine = MagicMock()
        self.mock_pyaudio = MagicMock()
        self.mock_helper = MagicMock()
        self.mock_hugchat = MagicMock()
        self.mock_webbrowser = MagicMock()
        self.mock_google = MagicMock()
        self.mock_google.generativeai = MagicMock()

        # Configure config mock
        self.mock_config.ASSISTANT_NAME = "Jarvis"
        self.mock_config.LLM_KEY = "test_key"

        # Configure helper mock
        self.mock_helper.extract_yt_term = MagicMock()
        self.mock_helper.markdown_to_text = MagicMock()
        self.mock_helper.remove_words = MagicMock()

        # Patch sys.modules
        # Need to include 'google' in sys.modules
        # Also 'google.generativeai' to be safe
        self.modules_patcher = patch.dict(sys.modules, {
            'eel': self.mock_eel,
            'playsound': self.mock_playsound,
            'pyautogui': self.mock_pyautogui,
            'engine.command': self.mock_command,
            'engine.config': self.mock_config,
            'pywhatkit': self.mock_pywhatkit,
            'pvporcupine': self.mock_pvporcupine,
            'pyaudio': self.mock_pyaudio,
            'engine.helper': self.mock_helper,
            'hugchat': self.mock_hugchat,
            'webbrowser': self.mock_webbrowser,
            'google': self.mock_google,
            'google.generativeai': self.mock_google.generativeai
        })
        self.modules_patcher.start()

        # Mock sqlite3 connect
        # Patch 'sqlite3' module directly if it was already imported,
        # but here we patch 'sqlite3.connect' inside whatever namespace uses it?
        # No, patch('sqlite3.connect') patches sqlite3.connect where it is imported.
        # But wait, engine/features.py imports sqlite3.
        # If I patch 'sqlite3.connect', it patches sqlite3.connect in the sqlite3 module.
        self.sqlite3_patcher = patch('sqlite3.connect')
        self.mock_connect = self.sqlite3_patcher.start()
        self.mock_con = MagicMock()
        self.mock_cursor = MagicMock()
        self.mock_connect.return_value = self.mock_con
        self.mock_con.cursor.return_value = self.mock_cursor

        # Import engine.features
        if 'engine.features' in sys.modules:
            import engine.features
            importlib.reload(engine.features)
        else:
            import engine.features
        self.features = engine.features

    def tearDown(self):
        self.sqlite3_patcher.stop()
        self.modules_patcher.stop()
        if 'engine.features' in sys.modules:
             del sys.modules['engine.features']

    def test_addSysCommand(self):
        key = "open calculator"
        value = "calc.exe"

        # Call the function
        self.features.addSysCommand(key, value)

        # Verify cursor.execute was called correctly
        # The function uses the global 'cursor' object in engine/features.py
        # which comes from con.cursor()
        # So we check if our mock_cursor.execute was called
        self.mock_cursor.execute.assert_called_with(
            '''INSERT INTO sys_command VALUES (?, ?, ?)''',
            (None, key, value)
        )

        # Verify con.commit was called
        self.mock_con.commit.assert_called_once()

if __name__ == '__main__':
    unittest.main()
