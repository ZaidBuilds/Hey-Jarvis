import unittest
from unittest.mock import patch, MagicMock, call
import sys
import os

# Add the parent directory to sys.path to allow importing from engine
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from engine import helper

class TestHelper(unittest.TestCase):

    def test_extract_yt_term(self):
        # Test valid command
        command = "play shape of you on youtube"
        expected = "shape of you"
        self.assertEqual(helper.extract_yt_term(command), expected)

        # Test with extra spaces
        command = "play  despacito   on  youtube"
        expected = "despacito"
        self.assertEqual(helper.extract_yt_term(command), expected)

        # Test case insensitivity
        command = "PLAY something ON YOUTUBE"
        expected = "something"
        self.assertEqual(helper.extract_yt_term(command), expected)

        # Test invalid command
        command = "play something on spotify"
        self.assertIsNone(helper.extract_yt_term(command))

        # Test empty command
        command = ""
        self.assertIsNone(helper.extract_yt_term(command))

    def test_remove_words(self):
        # Test basic removal
        input_string = "hello world this is a test"
        words_to_remove = ["this", "is", "a"]
        expected = "hello world test"
        self.assertEqual(helper.remove_words(input_string, words_to_remove), expected)

        # Test case sensitivity: input word converted to lower for check
        input_string = "Hello World"
        words_to_remove = ["hello"]
        expected = "World" # 'Hello'.lower() is 'hello', so it is removed
        self.assertEqual(helper.remove_words(input_string, words_to_remove), expected)

        # Test words not in list
        input_string = "keep these words"
        words_to_remove = ["remove", "other"]
        expected = "keep these words"
        self.assertEqual(helper.remove_words(input_string, words_to_remove), expected)

        # Test empty input
        input_string = ""
        words_to_remove = ["something"]
        expected = ""
        self.assertEqual(helper.remove_words(input_string, words_to_remove), expected)

    @patch('engine.helper.os.system')
    @patch('engine.helper.time.sleep')
    def test_keyEvent(self, mock_sleep, mock_system):
        key_code = 26
        helper.keyEvent(key_code)

        mock_system.assert_called_once_with(f'adb shell input keyevent {key_code}')
        mock_sleep.assert_called_once_with(1)

    @patch('engine.helper.os.system')
    @patch('engine.helper.time.sleep')
    def test_tapEvents(self, mock_sleep, mock_system):
        x, y = 100, 200
        helper.tapEvents(x, y)

        mock_system.assert_called_once_with(f'adb shell input tap {x} {y}')
        mock_sleep.assert_called_once_with(1)

    @patch('engine.helper.os.system')
    @patch('engine.helper.time.sleep')
    def test_adbInput(self, mock_sleep, mock_system):
        message = "hello world"
        helper.adbInput(message)

        mock_system.assert_called_once_with(f'adb shell input text "{message}"')
        mock_sleep.assert_called_once_with(1)

    @patch('engine.helper.keyEvent')
    def test_goback(self, mock_keyEvent):
        key_code = 4
        helper.goback(key_code)

        self.assertEqual(mock_keyEvent.call_count, 6)
        mock_keyEvent.assert_has_calls([call(key_code)] * 6)

    def test_replace_spaces_with_percent_s(self):
        input_string = "hello world test"
        expected = "hello%sworld%stest"
        self.assertEqual(helper.replace_spaces_with_percent_s(input_string), expected)

        # Test string with no spaces
        input_string = "nospaces"
        expected = "nospaces"
        self.assertEqual(helper.replace_spaces_with_percent_s(input_string), expected)

    def test_markdown_to_text(self):
        # Test basic markdown
        md = "**Bold** and *Italic*"
        expected = "Bold and Italic"
        self.assertEqual(helper.markdown_to_text(md), expected)

        # Test link
        md = "[Link](http://example.com)"
        expected = "Link"
        self.assertEqual(helper.markdown_to_text(md), expected)

        # Test plain text
        md = "Just plain text"
        expected = "Just plain text"
        self.assertEqual(helper.markdown_to_text(md), expected)

if __name__ == '__main__':
    unittest.main()
