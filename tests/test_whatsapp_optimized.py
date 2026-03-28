
import unittest
from unittest.mock import MagicMock, patch
import sys
import os
import time

# Mock dependencies before importing features
sys.modules['pyautogui'] = MagicMock()
sys.modules['pywhatkit'] = MagicMock()
sys.modules['playsound'] = MagicMock()
sys.modules['eel'] = MagicMock()
sys.modules['pyaudio'] = MagicMock()
sys.modules['pvporcupine'] = MagicMock()
sys.modules['hugchat'] = MagicMock()

mock_google = MagicMock()
sys.modules['google'] = mock_google
sys.modules['google.generativeai'] = MagicMock()

sys.modules['pyttsx3'] = MagicMock()
sys.modules['speech_recognition'] = MagicMock()
sys.modules['markdown2'] = MagicMock()
sys.modules['bs4'] = MagicMock()

# Handle ctypes.windll on Linux
import ctypes
if not hasattr(ctypes, 'windll'):
    ctypes.windll = MagicMock()

# Mock engine.command.speak
mock_speak = MagicMock()
sys.modules['engine.command'] = MagicMock()
sys.modules['engine.command'].speak = mock_speak

# Now import the function to test
sys.path.append(os.getcwd())

try:
    from engine.features import whatsApp
except ImportError as e:
    print(f"Import failed: {e}")
    sys.exit(1)

class TestWhatsAppOptimized(unittest.TestCase):
    @patch('engine.features.subprocess.run')
    @patch('engine.features.time.sleep')
    @patch('engine.features.pyautogui')
    def test_whatsapp_fast_return(self, mock_pyautogui, mock_sleep, mock_subprocess):
        # We need to mock ctypes.windll.user32 behaviors
        # Since we monkeypatched ctypes.windll above, we can configure it here

        mock_user32 = ctypes.windll.user32

        # Mock GetForegroundWindow to return a handle
        mock_user32.GetForegroundWindow.return_value = 12345

        # Mock GetWindowTextLengthW to return length of "WhatsApp"
        mock_user32.GetWindowTextLengthW.return_value = 8

        # Mock GetWindowTextW to fill the buffer with "WhatsApp"
        def side_effect_GetWindowTextW(hwnd, buff, length):
            buff.value = "WhatsApp"
            return 8
        mock_user32.GetWindowTextW.side_effect = side_effect_GetWindowTextW

        mobile_no = "1234567890"
        message = "Hello"
        flag = "message"
        name = "Test User"

        # Run whatsApp
        whatsApp(mobile_no, message, flag, name)

        # Verification
        # If optimization works, sleep should NOT be called with 5 seconds

        # Check if sleep(5) was NOT called
        try:
            mock_sleep.assert_any_call(5)
            self.fail("time.sleep(5) was called! Optimization failed.")
        except AssertionError:
            pass # Good, sleep(5) was not called

        # Check total sleep time (approx)
        total_sleep = sum([call.args[0] for call in mock_sleep.call_args_list])
        self.assertLess(total_sleep, 2.0, "Total sleep time should be less than 2 seconds if window appears immediately")

    @patch('engine.features.subprocess.run')
    @patch('engine.features.time.sleep')
    @patch('engine.features.pyautogui')
    @patch('engine.features.time.time') # Mock time.time to control the loop
    def test_whatsapp_slow_return(self, mock_time, mock_pyautogui, mock_sleep, mock_subprocess):
        # We need to simulate GetForegroundWindow and GetWindowTextW
        mock_user32 = ctypes.windll.user32

        # Scenario: Window title is "" for first 3 checks, then "WhatsApp"
        # We need to mock time.time() to increment
        # The loop uses time.time() - start_time < timeout

        start_time = 1000.0
        # Sequence of time.time() calls:
        # 1. start_time = time.time() -> 1000
        # 2. while check: time.time() -> 1000.0 (diff 0) -> loop body
        # 3. get_active_window_title -> returns ""
        # 4. sleep(0.5)
        # 5. while check: time.time() -> 1000.5 (diff 0.5) -> loop body
        # 6. get_active_window_title -> returns ""
        # 7. sleep(0.5)
        # 8. while check: time.time() -> 1001.0 (diff 1.0) -> loop body
        # 9. get_active_window_title -> returns "WhatsApp" -> return True

        mock_time.side_effect = [
            1000.0, # start_time
            1000.0, # check 1
            1000.5, # check 2
            1001.0  # check 3
        ]

        # Mock window title behavior
        def side_effect_GetWindowTextW(hwnd, buff, length):
            # We determine what to return based on how many times called
            # call_count starts at 0, increments on each call
            if mock_user32.GetWindowTextW.call_count <= 2:
                buff.value = "Not WhatsApp"
            else:
                buff.value = "WhatsApp"
            return 8

        mock_user32.GetWindowTextW.side_effect = side_effect_GetWindowTextW
        # Reset call count
        mock_user32.GetWindowTextW.call_count = 0 # This might not work as expected on MagicMock
        # Better: create a counter in closure
        self.call_count = 0
        def side_effect_GetWindowTextW_closure(hwnd, buff, length):
            self.call_count += 1
            if self.call_count <= 2:
                buff.value = "Not WhatsApp"
            else:
                buff.value = "WhatsApp"
            return 8
        mock_user32.GetWindowTextW.side_effect = side_effect_GetWindowTextW_closure

        mobile_no = "1234567890"
        message = "Hello"
        flag = "message"
        name = "Test User"

        whatsApp(mobile_no, message, flag, name)

        # Verification
        # Should have slept 0.5 * 2 = 1.0 second (approx)
        # mock_sleep should be called with 0.5
        mock_sleep.assert_any_call(0.5)

        # Should not sleep 5
        try:
            mock_sleep.assert_any_call(5)
            self.fail("time.sleep(5) was called! Optimization failed.")
        except AssertionError:
            pass

if __name__ == '__main__':
    unittest.main()
