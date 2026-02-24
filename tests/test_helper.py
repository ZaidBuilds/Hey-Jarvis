import unittest
from unittest.mock import patch, call
import sys
import os

# Add the project root to sys.path to ensure engine can be imported
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from engine.helper import (
    extract_yt_term,
    remove_words,
    keyEvent,
    tapEvents,
    adbInput,
    goback,
    replace_spaces_with_percent_s,
    markdown_to_text
)

class TestHelper(unittest.TestCase):

    def test_extract_yt_term(self):
        """Test extraction of search terms from commands."""
        self.assertEqual(extract_yt_term("play something on youtube"), "something")
        self.assertEqual(extract_yt_term("Play Another Song on Youtube"), "Another Song")
        self.assertIsNone(extract_yt_term("play something on spotify"))
        self.assertIsNone(extract_yt_term("open youtube"))
        # Test with extra spaces
        self.assertEqual(extract_yt_term("play  my song  on youtube"), "my song")

    def test_remove_words(self):
        """Test removal of specified words from a string."""
        input_str = "play something on youtube"
        words_to_remove = ["play", "on", "youtube"]
        self.assertEqual(remove_words(input_str, words_to_remove), "something")

        # Test case sensitivity
        input_str = "Play Something On Youtube"
        self.assertEqual(remove_words(input_str, words_to_remove), "Something")

        # Test empty removal list
        self.assertEqual(remove_words("hello world", []), "hello world")

    @patch('engine.helper.os.system')
    @patch('engine.helper.time.sleep')
    def test_keyEvent(self, mock_sleep, mock_system):
        """Test execution of key events via ADB."""
        keyEvent(123)
        mock_system.assert_called_with('adb shell input keyevent 123')
        mock_sleep.assert_called_with(1)

    @patch('engine.helper.os.system')
    @patch('engine.helper.time.sleep')
    def test_tapEvents(self, mock_sleep, mock_system):
        """Test execution of tap events via ADB."""
        tapEvents(100, 200)
        mock_system.assert_called_with('adb shell input tap 100 200')
        mock_sleep.assert_called_with(1)

    @patch('engine.helper.os.system')
    @patch('engine.helper.time.sleep')
    def test_adbInput(self, mock_sleep, mock_system):
        """Test execution of text input via ADB."""
        adbInput("hello world")
        mock_system.assert_called_with('adb shell input text "hello world"')
        mock_sleep.assert_called_with(1)

    @patch('engine.helper.keyEvent')
    def test_goback(self, mock_keyEvent):
        """Test the goback function calls keyEvent multiple times."""
        goback(4) # 4 is commonly BACK code
        self.assertEqual(mock_keyEvent.call_count, 6)
        mock_keyEvent.assert_called_with(4)

    def test_replace_spaces_with_percent_s(self):
        """Test replacement of spaces with %s."""
        self.assertEqual(replace_spaces_with_percent_s("hello world"), "hello%sworld")
        self.assertEqual(replace_spaces_with_percent_s("hello"), "hello")
        self.assertEqual(replace_spaces_with_percent_s(""), "")

    def test_markdown_to_text(self):
        """Test conversion of markdown to plain text."""
        md = "**bold** and *italic*"
        # markdown2 converts **bold** to <strong>bold</strong>, etc.
        # BeautifulSoup then strips tags.
        # Result should be "bold and italic"
        self.assertEqual(markdown_to_text(md), "bold and italic")

        md_link = "[Link](http://example.com)"
        self.assertEqual(markdown_to_text(md_link), "Link")

if __name__ == '__main__':
    unittest.main()
