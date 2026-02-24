
import sys
import unittest
from unittest.mock import MagicMock
import sqlite3

class TestDBRefactor(unittest.TestCase):
    def setUp(self):
        # Mock dependencies
        sys.modules['eel'] = MagicMock()
        sys.modules['playsound'] = MagicMock()
        sys.modules['pyautogui'] = MagicMock()
        sys.modules['pyttsx3'] = MagicMock()
        sys.modules['speech_recognition'] = MagicMock()
        sys.modules['pywhatkit'] = MagicMock()
        sys.modules['wikipedia'] = MagicMock()
        sys.modules['google'] = MagicMock()
        sys.modules['google.generativeai'] = MagicMock()
        sys.modules['hugchat'] = MagicMock()
        sys.modules['pvporcupine'] = MagicMock()
        sys.modules['pyaudio'] = MagicMock()
        sys.modules['markdown2'] = MagicMock()
        sys.modules['bs4'] = MagicMock()

    def test_features_db_connection(self):
        # We need to clear engine.features from sys.modules if it was already imported
        if 'engine.features' in sys.modules:
            del sys.modules['engine.features']

        import engine.features

        self.assertTrue(hasattr(engine.features, 'con'))
        self.assertTrue(hasattr(engine.features, 'cursor'))

        self.assertIsInstance(engine.features.con, sqlite3.Connection)
        self.assertIsInstance(engine.features.cursor, sqlite3.Cursor)

if __name__ == '__main__':
    unittest.main()
