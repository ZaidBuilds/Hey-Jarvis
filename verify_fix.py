import sys
from unittest.mock import MagicMock
sys.modules['markdown2'] = MagicMock()
sys.modules['bs4'] = MagicMock()

import unittest
import subprocess
from engine.helper import keyEvent, tapEvents, adbInput

class TestHelperVulnerability(unittest.TestCase):
    def setUp(self):
        self.original_run = subprocess.run
        self.calls = []
        subprocess.run = self.mock_run

    def tearDown(self):
        subprocess.run = self.original_run

    def mock_run(self, args, **kwargs):
        self.calls.append((args, kwargs))
        return MagicMock()

    def test_key_event_standard(self):
        keyEvent(3)
        self.assertEqual(len(self.calls), 1)
        self.assertEqual(self.calls[0][0], ['adb', 'shell', 'input', 'keyevent', '3'])
        self.assertEqual(self.calls[0][1].get('shell'), False)

    def test_key_event_injection(self):
        payload = "3; rm -rf /"
        keyEvent(payload)
        self.assertEqual(len(self.calls), 1)
        self.assertEqual(self.calls[0][0], ['adb', 'shell', 'input', 'keyevent', '3; rm -rf /'])
        self.assertEqual(self.calls[0][1].get('shell'), False)

    def test_tap_events_standard(self):
        tapEvents(100, 200)
        self.assertEqual(self.calls[0][0], ['adb', 'shell', 'input', 'tap', '100', '200'])

    def test_adb_input_standard(self):
        adbInput("hello")
        self.assertEqual(self.calls[0][0], ['adb', 'shell', 'input', 'text', 'hello'])

if __name__ == '__main__':
    unittest.main()
