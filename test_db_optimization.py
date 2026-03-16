import unittest
from unittest.mock import MagicMock
import sys

# Mock external dependencies
sys.modules['playsound'] = MagicMock()
sys.modules['eel'] = MagicMock()
sys.modules['pyaudio'] = MagicMock()
sys.modules['pyautogui'] = MagicMock()
sys.modules['pywhatkit'] = MagicMock()
sys.modules['pvporcupine'] = MagicMock()
sys.modules['hugchat'] = MagicMock()
sys.modules['markdown2'] = MagicMock()
sys.modules['bs4'] = MagicMock()
sys.modules['google'] = MagicMock()
sys.modules['google.generativeai'] = MagicMock()
sys.modules['pyttsx3'] = MagicMock()
sys.modules['speech_recognition'] = MagicMock()

import engine.db
import engine.features
from engine.helper import remove_words

class TestOptimization(unittest.TestCase):
    def test_features_uses_shared_db(self):
        self.assertIsNotNone(engine.features.con)
        self.assertIsNotNone(engine.features.cursor)
        self.assertEqual(engine.features.con, engine.db.con)
        self.assertEqual(engine.features.cursor, engine.db.cursor)

    def test_remove_words_optimized(self):
        res = remove_words("hello to the world", ["to", "the"])
        self.assertEqual(res, "hello world")

if __name__ == '__main__':
    unittest.main()
