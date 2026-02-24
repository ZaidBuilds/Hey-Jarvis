import unittest
import sys
from unittest.mock import MagicMock, patch

# Mock third-party dependencies before they are imported
sys.modules['playsound'] = MagicMock()
sys.modules['eel'] = MagicMock()
sys.modules['pyautogui'] = MagicMock()
sys.modules['pywhatkit'] = MagicMock()
sys.modules['hugchat'] = MagicMock()
sys.modules['pyttsx3'] = MagicMock()
sys.modules['speech_recognition'] = MagicMock()
sys.modules['pvporcupine'] = MagicMock()
sys.modules['pyaudio'] = MagicMock()
sys.modules['google'] = MagicMock()
sys.modules['google.generativeai'] = MagicMock()
sys.modules['markdown2'] = MagicMock()
sys.modules['pyowm'] = MagicMock()
sys.modules['bs4'] = MagicMock()

class TestImport(unittest.TestCase):
    def test_import_side_effects(self):
        # We need to clean up sys.modules to force re-import of engine.features
        if 'engine.features' in sys.modules:
            del sys.modules['engine.features']

        with patch('sqlite3.connect') as mock_connect:
            import engine.features
            # This assertion confirms that the import DOES NOT trigger a database connection
            mock_connect.assert_not_called()
            print("Import did not trigger connection as expected")

if __name__ == '__main__':
    unittest.main()
