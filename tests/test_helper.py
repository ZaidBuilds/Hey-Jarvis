import unittest
from unittest.mock import patch, MagicMock
import sys
import os

# Mock dependencies before importing engine.helper
sys.modules['markdown2'] = MagicMock()
sys.modules['bs4'] = MagicMock()

from engine import helper

class TestHelper(unittest.TestCase):
    @patch('engine.helper.os.system')
    @patch('engine.helper.time.sleep')
    def test_tapEvents(self, mock_sleep, mock_system):
        helper.tapEvents(100, 200)

        # Check if os.system was called with the correct command
        mock_system.assert_called_with('adb shell input tap 100 200')

        # Check if time.sleep was NOT called after optimization
        mock_sleep.assert_not_called()

if __name__ == '__main__':
    unittest.main()
