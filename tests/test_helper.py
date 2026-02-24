import sys
import unittest
from unittest.mock import MagicMock

# Mock dependencies before import
sys.modules['markdown2'] = MagicMock()
sys.modules['bs4'] = MagicMock()

# Now import the module under test
from engine.helper import extract_yt_term

class TestExtractYtTerm(unittest.TestCase):
    def test_extract_yt_term_valid(self):
        """Test valid command extraction."""
        command = "play despacito on youtube"
        expected = "despacito"
        result = extract_yt_term(command)
        self.assertEqual(result, expected)

    def test_extract_yt_term_case_insensitivity(self):
        """Test case insensitivity."""
        command = "Play DESPACITO On YouTube"
        expected = "DESPACITO"
        result = extract_yt_term(command)
        self.assertEqual(result, expected)

    def test_extract_yt_term_no_match(self):
        """Test command with no match."""
        command = "play song on spotify"
        result = extract_yt_term(command)
        self.assertIsNone(result)

    def test_extract_yt_term_extra_spaces(self):
        """Test command with extra spaces."""
        command = "play    spaced song    on youtube"
        expected = "spaced song"
        result = extract_yt_term(command)
        self.assertEqual(result, expected)

    def test_extract_yt_term_multiple_words(self):
        """Test command with multiple words."""
        command = "play a long song title on youtube"
        expected = "a long song title"
        result = extract_yt_term(command)
        self.assertEqual(result, expected)

    def test_extract_yt_term_empty(self):
        """Test empty string."""
        command = ""
        result = extract_yt_term(command)
        self.assertIsNone(result)

    def test_extract_yt_term_partial(self):
        """Test partial command that shouldn't match."""
        command = "play on youtube"
        result = extract_yt_term(command)
        self.assertIsNone(result)

if __name__ == '__main__':
    unittest.main()
