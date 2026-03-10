import unittest
from unittest.mock import MagicMock, call
import sys

# Mock external dependencies to allow import
sys.modules['playsound'] = MagicMock()
sys.modules['eel'] = MagicMock()
sys.modules['pyautogui'] = MagicMock()
sys.modules['pywhatkit'] = MagicMock()
sys.modules['pyaudio'] = MagicMock()
sys.modules['pvporcupine'] = MagicMock()
sys.modules['hugchat'] = MagicMock()
sys.modules['markdown2'] = MagicMock()
sys.modules['bs4'] = MagicMock()
sys.modules['google'] = MagicMock()
sys.modules['google.generativeai'] = MagicMock()
sys.modules['pyttsx3'] = MagicMock()
sys.modules['speech_recognition'] = MagicMock()

import sqlite3
sqlite3.connect = MagicMock()

import engine.features

class TestWhatsAppPerf(unittest.TestCase):
    def setUp(self):
        sqlite3.connect.reset_mock()
        engine.features.subprocess.run = MagicMock()
        engine.features.time.sleep = MagicMock()
        engine.features.speak = MagicMock()
        self.mock_pyautogui = sys.modules['pyautogui']
        self.mock_pyautogui.reset_mock()
        # Reset side effects and return values for key methods
        self.mock_pyautogui.getWindowsWithTitle.side_effect = None
        self.mock_pyautogui.getWindowsWithTitle.return_value = []

    def test_whatsapp_fast_detection(self):
        """Window found and active immediately."""
        mock_window = MagicMock()
        mock_window.isActive = True
        self.mock_pyautogui.getWindowsWithTitle.return_value = [mock_window]

        engine.features.whatsApp("123", "msg", "message", "User")

        # subprocess.run called once
        self.assertEqual(engine.features.subprocess.run.call_count, 1)

        # Sleep calls should be 0 because it breaks immediately
        sleep_calls = engine.features.time.sleep.mock_calls
        self.assertEqual(len(sleep_calls), 0, f"Expected 0 sleep calls, got {sleep_calls}")

    def test_whatsapp_delayed_detection(self):
        """Window found after a few tries."""
        mock_window_inactive = MagicMock()
        mock_window_inactive.isActive = False

        mock_window_active = MagicMock()
        mock_window_active.isActive = True

        # 1st call: empty list (not found) -> sleep
        # 2nd call: found but inactive -> activate -> still inactive (mock obj state) -> sleep
        # 3rd call: found and active -> break
        self.mock_pyautogui.getWindowsWithTitle.side_effect = [
            [],
            [mock_window_inactive],
            [mock_window_active]
        ]

        engine.features.whatsApp("123", "msg", "message", "User")

        # subprocess.run called once
        self.assertEqual(engine.features.subprocess.run.call_count, 1)

        # Sleep calls: 2 times
        sleep_calls = engine.features.time.sleep.mock_calls
        self.assertEqual(len(sleep_calls), 2)
        self.assertEqual(sleep_calls[0], call(0.5))

    def test_whatsapp_timeout(self):
        """Window never found."""
        self.mock_pyautogui.getWindowsWithTitle.return_value = []

        engine.features.whatsApp("123", "msg", "message", "User")

        # subprocess.run called TWICE (initial + fallback)
        self.assertEqual(engine.features.subprocess.run.call_count, 2)

        # Sleep calls: 10 times of 0.5
        sleep_calls = engine.features.time.sleep.mock_calls
        self.assertEqual(len(sleep_calls), 10)
        self.assertEqual(sleep_calls[0], call(0.5))

    def test_whatsapp_error_fallback(self):
        """PyAutoGUI raises exception (e.g. non-Windows)."""
        self.mock_pyautogui.getWindowsWithTitle.side_effect = AttributeError("Not implemented")

        engine.features.whatsApp("123", "msg", "message", "User")

        # Exception caught -> print -> time.sleep(5)
        # subprocess.run called TWICE (initial + fallback)
        self.assertEqual(engine.features.subprocess.run.call_count, 2)

        # Sleep calls: 1 call of 5
        sleep_calls = engine.features.time.sleep.mock_calls
        self.assertEqual(len(sleep_calls), 1)
        self.assertEqual(sleep_calls[0], call(5))

if __name__ == '__main__':
    unittest.main()
