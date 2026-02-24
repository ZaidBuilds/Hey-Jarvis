import sys
import unittest
from unittest.mock import MagicMock, patch

# Mock modules before importing engine.features
sys.modules['eel'] = MagicMock()
sys.modules['playsound'] = MagicMock()
sys.modules['pyaudio'] = MagicMock()
sys.modules['pyautogui'] = MagicMock()
sys.modules['pywhatkit'] = MagicMock()
sys.modules['pvporcupine'] = MagicMock()
sys.modules['hugchat'] = MagicMock()
sys.modules['google'] = MagicMock()
sys.modules['google.generativeai'] = MagicMock()

# Mock engine modules
engine_command_mock = MagicMock()
engine_command_mock.speak = MagicMock()
sys.modules['engine.command'] = engine_command_mock

engine_config_mock = MagicMock()
engine_config_mock.ASSISTANT_NAME = 'jarvis'
engine_config_mock.LLM_KEY = 'fake_key'
sys.modules['engine.config'] = engine_config_mock

engine_helper_mock = MagicMock()
sys.modules['engine.helper'] = engine_helper_mock


class TestWhatsAppSecurity(unittest.TestCase):
    def setUp(self):
        # We need to patch sqlite3.connect because it's called at module level in engine/features.py
        self.sqlite_patcher = patch('sqlite3.connect')
        self.mock_connect = self.sqlite_patcher.start()
        self.mock_con = MagicMock()
        self.mock_cursor = MagicMock()
        self.mock_connect.return_value = self.mock_con
        self.mock_con.cursor.return_value = self.mock_cursor

        # Now we can safely import engine.features
        # We reload it to ensure mocks are applied if it was already imported
        if 'engine.features' in sys.modules:
            import importlib
            import engine.features
            importlib.reload(engine.features)
        else:
            import engine.features

        self.features = sys.modules['engine.features']

    def tearDown(self):
        self.sqlite_patcher.stop()

    @patch('engine.features.webbrowser.open')
    def test_whatsapp_vulnerability(self, mock_webbrowser_open):
        # Define test inputs
        mobile_no = '+1234567890'
        message = 'Hello World'
        flag = 'message'
        name = 'John Doe'

        # Call the function
        self.features.whatsApp(mobile_no, message, flag, name)

        # Assert that webbrowser.open WAS called
        self.assertTrue(mock_webbrowser_open.called, "webbrowser.open was NOT called.")

        # Assert that subprocess is not imported in engine.features
        self.assertFalse(hasattr(self.features, 'subprocess'), "subprocess should not be imported in engine.features")

if __name__ == '__main__':
    unittest.main()
