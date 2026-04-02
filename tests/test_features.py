
import unittest
from unittest.mock import MagicMock, patch
import sys
import os
import re

# Mock dependencies before importing engine.features
sys.modules['playsound'] = MagicMock()
sys.modules['eel'] = MagicMock()
sys.modules['pyautogui'] = MagicMock()
sys.modules['pywhatkit'] = MagicMock()
sys.modules['pvporcupine'] = MagicMock()
sys.modules['hugchat'] = MagicMock()
sys.modules['engine.command'] = MagicMock()
sys.modules['engine.config'] = MagicMock()
sys.modules['google'] = MagicMock()
sys.modules['google.generativeai'] = MagicMock()
sys.modules['sqlite3'] = MagicMock()
sys.modules['markdown2'] = MagicMock()
sys.modules['bs4'] = MagicMock()
sys.modules['struct'] = MagicMock()

# Mock engine.db
sys.modules['engine.db'] = MagicMock()
sys.modules['engine.db'].con = MagicMock()
sys.modules['engine.db'].cursor = MagicMock()

from engine.features import makeCall

class TestMakeCall(unittest.TestCase):

    @patch('engine.features.subprocess.run')
    @patch('engine.features.os.system')
    @patch('engine.features.speak')
    def test_makeCall_secure(self, mock_speak, mock_os_system, mock_subprocess_run):
        name = "Test User"
        mobileNo = "1234567890"

        makeCall(name, mobileNo)

        # Verify os.system is NOT called
        mock_os_system.assert_not_called()

        # Verify subprocess.run is called with a list
        expected_command = ['adb', 'shell', 'am', 'start', '-a', 'android.intent.action.CALL', '-d', 'tel:1234567890']
        mock_subprocess_run.assert_called_once()
        args, _ = mock_subprocess_run.call_args
        self.assertEqual(args[0], expected_command)

    @patch('engine.features.subprocess.run')
    @patch('engine.features.os.system')
    @patch('engine.features.speak')
    def test_makeCall_sanitize_input(self, mock_speak, mock_os_system, mock_subprocess_run):
        name = "Test User"
        mobileNo = "123-456-7890; rm -rf /"

        makeCall(name, mobileNo)

        # Verify os.system is NOT called
        mock_os_system.assert_not_called()

        # Verify subprocess.run is called with SANITIZED input
        # "123-456-7890; rm -rf /" -> "1234567890" (only digits)
        # Note: replace(" ", "") removes spaces first, so "123-456-7890;rm-rf/"
        # re.sub(r'[^0-9+*#]', '', ...) removes -, ;, r, m, f, /

        expected_mobile = "1234567890"
        expected_command = ['adb', 'shell', 'am', 'start', '-a', 'android.intent.action.CALL', '-d', 'tel:' + expected_mobile]

        mock_subprocess_run.assert_called_once()
        args, _ = mock_subprocess_run.call_args
        self.assertEqual(args[0], expected_command)

    @patch('engine.features.subprocess.run')
    @patch('engine.features.os.system')
    @patch('engine.features.speak')
    def test_makeCall_preserve_valid_chars(self, mock_speak, mock_os_system, mock_subprocess_run):
        name = "Test User"
        mobileNo = "+123*456#"

        makeCall(name, mobileNo)

        expected_command = ['adb', 'shell', 'am', 'start', '-a', 'android.intent.action.CALL', '-d', 'tel:+123*456#']
        mock_subprocess_run.assert_called_once()
        args, _ = mock_subprocess_run.call_args
        self.assertEqual(args[0], expected_command)

if __name__ == '__main__':
    unittest.main()
