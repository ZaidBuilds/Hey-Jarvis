import unittest
from unittest.mock import patch, call
import time
import sys
import os

# Add repo root to sys.path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

# Mock markdown2 before importing helper
sys.modules['markdown2'] = unittest.mock.MagicMock()
sys.modules['bs4'] = unittest.mock.MagicMock()

from engine.helper import goback, keyEvent, tapEvents, adbInput, remove_words

class TestHelper(unittest.TestCase):

    @patch('engine.helper.os.system')
    @patch('engine.helper.time.sleep')
    def test_goback_behavior(self, mock_sleep, mock_system):
        goback(4)

        # Expect 1 call to os.system with chained command
        self.assertEqual(mock_system.call_count, 1)
        args, _ = mock_system.call_args
        command = args[0]
        # Check that it contains multiple key events
        self.assertTrue(command.count('input keyevent 4') >= 6)

        # Expect 1 call to sleep(0.3)
        self.assertEqual(mock_sleep.call_count, 1)
        mock_sleep.assert_called_with(0.3)

    @patch('engine.helper.os.system')
    @patch('engine.helper.time.sleep')
    def test_keyEvent_behavior(self, mock_sleep, mock_system):
        keyEvent(4)
        self.assertEqual(mock_system.call_count, 1)
        mock_sleep.assert_called_with(0.3)

    @patch('engine.helper.os.system')
    @patch('engine.helper.time.sleep')
    def test_tapEvents_behavior(self, mock_sleep, mock_system):
        tapEvents(100, 200)
        self.assertEqual(mock_system.call_count, 1)
        mock_sleep.assert_called_with(0.3)

    @patch('engine.helper.os.system')
    @patch('engine.helper.time.sleep')
    def test_adbInput_behavior(self, mock_sleep, mock_system):
        adbInput("hello")
        self.assertEqual(mock_system.call_count, 1)
        mock_sleep.assert_called_with(0.3)

    def test_remove_words(self):
        result = remove_words("play song on youtube", ["play", "on"])
        self.assertEqual(result, "song youtube")

if __name__ == '__main__':
    unittest.main()
