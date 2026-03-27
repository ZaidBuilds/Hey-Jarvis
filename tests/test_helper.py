import unittest
from engine.helper import extract_yt_term

class TestExtractYtTerm(unittest.TestCase):
    def test_extract_yt_term_happy_path(self):
        """Test with a standard command."""
        command = "play Despacito on youtube"
        expected = "Despacito"
        self.assertEqual(extract_yt_term(command), expected)

    def test_extract_yt_term_case_insensitive(self):
        """Test with mixed case command."""
        command = "PLAY Despacito ON YOUTUBE"
        # The regex match is case-insensitive, but the capture group preserves original casing.
        expected = "Despacito"
        self.assertEqual(extract_yt_term(command), expected)

    def test_extract_yt_term_multiple_spaces(self):
        """Test with extra whitespace in command."""
        # Regex \s+ consumes one or more spaces, so extra spaces around the term are handled.
        command = "play   Despacito    on youtube"
        expected = "Despacito"
        self.assertEqual(extract_yt_term(command), expected)

        command = "play  Despacito  on  youtube"
        expected = "Despacito"
        self.assertEqual(extract_yt_term(command), expected)

    def test_extract_yt_term_song_with_spaces(self):
        """Test with a song name containing spaces."""
        command = "play Bohemian Rhapsody on youtube"
        expected = "Bohemian Rhapsody"
        self.assertEqual(extract_yt_term(command), expected)

    def test_extract_yt_term_no_match(self):
        """Test with a command that does not match the pattern."""
        command = "play something on spotify"
        self.assertIsNone(extract_yt_term(command))

    def test_extract_yt_term_partial_match_one_space(self):
        """Test with 'play on youtube' (one space) which should return None."""
        # Fails to match because \s+ requires at least one space between captured group and keywords.
        command = "play on youtube"
        self.assertIsNone(extract_yt_term(command))

    def test_extract_yt_term_partial_match_two_spaces(self):
        """Test with 'play  on youtube' (two spaces) which should return empty string."""
        # Matches because there are enough spaces for \s+ around the empty capture group.
        command = "play  on youtube"
        expected = ""
        self.assertEqual(extract_yt_term(command), expected)

    def test_extract_yt_term_empty_input(self):
        """Test with an empty string."""
        command = ""
        self.assertIsNone(extract_yt_term(command))

    def test_extract_yt_term_none_input(self):
        """Test with None input."""
        with self.assertRaises(TypeError):
            extract_yt_term(None)

if __name__ == '__main__':
    unittest.main()
