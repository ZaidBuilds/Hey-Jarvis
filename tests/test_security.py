
import sys
import os
import unittest
from unittest.mock import MagicMock, patch, call

# Add parent directory to sys.path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

# Mock external dependencies
sys.modules['playsound'] = MagicMock()
sys.modules['eel'] = MagicMock()
sys.modules['pyaudio'] = MagicMock()
sys.modules['pyautogui'] = MagicMock()
sys.modules['pywhatkit'] = MagicMock()
sys.modules['pvporcupine'] = MagicMock()
sys.modules['hugchat'] = MagicMock()
sys.modules['google'] = MagicMock()
sys.modules['google.generativeai'] = MagicMock()
sys.modules['pyttsx3'] = MagicMock()
sys.modules['speech_recognition'] = MagicMock()
sys.modules['markdown2'] = MagicMock()
sys.modules['bs4'] = MagicMock()

from engine.features import makeCall

class TestSecurity(unittest.TestCase):
    @patch('engine.features.speak')
    @patch('engine.features.subprocess.run')
    @patch('engine.features.os.system')
    def test_makeCall_security_fix(self, mock_os_system, mock_subprocess_run, mock_speak):
        # valid input (but with some spaces which should be removed)
        name = "Friend"
        mobileNo = "+91 98765 43210"

        makeCall(name, mobileNo)

        # Assert os.system was NOT called
        self.assertFalse(mock_os_system.called, f"FAIL: os.system was called with: {mock_os_system.call_args[0][0] if mock_os_system.called else ''}")

        # Assert subprocess.run WAS called with list
        self.assertTrue(mock_subprocess_run.called, "FAIL: subprocess.run was NOT called.")

        args, _ = mock_subprocess_run.call_args
        command = args[0]

        # We expect spaces to be removed, and other characters stripped except digits and +
        expected_mobile = "+919876543210"
        expected_command = ['adb', 'shell', 'am', 'start', '-a', 'android.intent.action.CALL', '-d', 'tel:' + expected_mobile]

        self.assertEqual(command, expected_command, f"FAIL: subprocess.run called with unexpected arguments.\nExpected: {expected_command}\nActual: {command}")
        self.assertIsInstance(command, list, "FAIL: subprocess.run called with string (vulnerable if shell=True is passed implicitly or explicitly).")

    @patch('engine.features.speak')
    @patch('engine.features.subprocess.run')
    @patch('engine.features.os.system')
    def test_makeCall_sanitization(self, mock_os_system, mock_subprocess_run, mock_speak):
        name = "Victim"
        # Input with potentially problematic characters
        mobileNo = "(123) 456-7890; malicious"

        makeCall(name, mobileNo)

        # Should sanitize to 1234567890
        # "malicious" has no digits or + so it's gone.

        self.assertTrue(mock_subprocess_run.called, "FAIL: subprocess.run should be called with sanitized input.")
        args, _ = mock_subprocess_run.call_args
        command = args[0]

        expected_mobile = "1234567890"
        expected_command = ['adb', 'shell', 'am', 'start', '-a', 'android.intent.action.CALL', '-d', 'tel:' + expected_mobile]

        self.assertEqual(command, expected_command, f"FAIL: subprocess.run called with unexpected arguments.\nExpected: {expected_command}\nActual: {command}")

    @patch('engine.features.speak')
    @patch('engine.features.subprocess.run')
    @patch('engine.features.os.system')
    def test_makeCall_empty_after_sanitization(self, mock_os_system, mock_subprocess_run, mock_speak):
        name = "Victim"
        # Input with only invalid characters
        mobileNo = "invalid input"

        makeCall(name, mobileNo)

        # Should NOT call subprocess.run
        self.assertFalse(mock_subprocess_run.called, "FAIL: subprocess.run was called with empty/invalid input.")
        self.assertFalse(mock_os_system.called, "FAIL: os.system was called.")

if __name__ == "__main__":
    unittest.main()
