
import unittest
from unittest.mock import patch, MagicMock
import sys
import os

# Mock dependencies before importing engine.helper
sys.modules['markdown2'] = MagicMock()
sys.modules['bs4'] = MagicMock()

# Add project root to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from engine.helper import adbInput, keyEvent, tapEvents, goback, remove_words

class TestHelper(unittest.TestCase):

    @patch('engine.helper.os.system')
    @patch('engine.helper.time.sleep')
    def test_adbInput(self, mock_sleep, mock_system):
        adbInput("test message")
        mock_system.assert_called_with('adb shell input text "test message"')
        # verify sleep is called with 0.05 (optimized behavior)
        mock_sleep.assert_called_with(0.05)

    @patch('engine.helper.os.system')
    @patch('engine.helper.time.sleep')
    def test_keyEvent(self, mock_sleep, mock_system):
        keyEvent(66)
        mock_system.assert_called_with('adb shell input keyevent 66')
        mock_sleep.assert_called_with(1)

    @patch('engine.helper.os.system')
    @patch('engine.helper.time.sleep')
    def test_tapEvents(self, mock_sleep, mock_system):
        tapEvents(100, 200)
        mock_system.assert_called_with('adb shell input tap 100 200')
        mock_sleep.assert_called_with(1)

    @patch('engine.helper.os.system')
    @patch('engine.helper.time.sleep')
    def test_goback(self, mock_sleep, mock_system):
        goback(4)
        # goback calls keyEvent 6 times
        self.assertEqual(mock_system.call_count, 6)
        mock_system.assert_any_call('adb shell input keyevent 4')
        self.assertEqual(mock_sleep.call_count, 6)

    def test_remove_words(self):
        input_string = "hello world jarvis"
        words_to_remove = ["jarvis"]
        result = remove_words(input_string, words_to_remove)
        self.assertEqual(result, "hello world")

if __name__ == '__main__':
    unittest.main()
