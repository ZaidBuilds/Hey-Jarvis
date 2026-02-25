import unittest
from unittest.mock import MagicMock
import sys
import os

# Add root directory to sys.path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

# Mock dependencies before import
sys.modules['markdown2'] = MagicMock()
sys.modules['bs4'] = MagicMock()

import engine.helper
from engine.helper import remove_words

class TestHelper(unittest.TestCase):
    def setUp(self):
        # We need to mock os and time after import, as they are used inside functions
        self.os_system_mock = MagicMock()
        self.time_sleep_mock = MagicMock()

        # Patch the imported modules in engine.helper
        engine.helper.os.system = self.os_system_mock
        engine.helper.time.sleep = self.time_sleep_mock

    def test_remove_words(self):
        input_str = "make a phone call to john"
        words_to_remove = ["make", "a", "phone", "call", "to"]
        result = remove_words(input_str, words_to_remove)
        self.assertEqual(result, "john")

    def test_keyEvent(self):
        engine.helper.keyEvent(4)
        self.os_system_mock.assert_called_with('adb shell input keyevent 4')
        self.time_sleep_mock.assert_called_with(0.3) # Optimized from 1.0
        self.assertEqual(self.time_sleep_mock.call_count, 1)

    def test_goback(self):
        engine.helper.goback(4)
        # Verify os.system was called 1 time (batched)
        self.os_system_mock.assert_called_with('adb shell input keyevent 4 4 4 4 4 4')
        self.assertEqual(self.os_system_mock.call_count, 1) # Optimized from 6
        # Verify time.sleep was called 1 time
        self.time_sleep_mock.assert_called_with(0.3) # Optimized from 6 calls of 1s
        self.assertEqual(self.time_sleep_mock.call_count, 1)

    def test_tapEvents(self):
        engine.helper.tapEvents(100, 200)
        self.os_system_mock.assert_called_with('adb shell input tap 100 200')
        self.time_sleep_mock.assert_called_with(0.3) # Optimized from 1.0
        self.assertEqual(self.time_sleep_mock.call_count, 1)

    def test_adbInput(self):
        engine.helper.adbInput("hello")
        self.os_system_mock.assert_called_with('adb shell input text "hello"')
        self.time_sleep_mock.assert_called_with(0.3) # Optimized from 1.0
        self.assertEqual(self.time_sleep_mock.call_count, 1)

if __name__ == '__main__':
    unittest.main()
