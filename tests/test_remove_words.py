import sys
from unittest.mock import MagicMock
import unittest

# Mock out missing dependencies for testing
sys.modules['markdown2'] = MagicMock()
sys.modules['bs4'] = MagicMock()

from engine.helper import remove_words

class TestRemoveWords(unittest.TestCase):
    def test_remove_words_basic(self):
        self.assertEqual(remove_words("open the browser", ["open", "the"]), "browser")
        self.assertEqual(remove_words("play a song", ["play", "a"]), "song")

    def test_case_insensitivity(self):
        self.assertEqual(remove_words("Open The browser", ["open", "the"]), "browser")
        self.assertEqual(remove_words("PLAY A SONG", ["play", "a"]), "SONG")

    def test_empty_string(self):
        self.assertEqual(remove_words("", ["open", "the"]), "")

    def test_empty_exclusion_list(self):
        self.assertEqual(remove_words("open the browser", []), "open the browser")

    def test_no_matches(self):
        self.assertEqual(remove_words("open the browser", ["close", "window"]), "open the browser")

if __name__ == '__main__':
    unittest.main()
