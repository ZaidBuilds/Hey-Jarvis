import os
import unittest
from unittest.mock import patch, MagicMock

# mock environment so we can import engine.features
import sys
sys.modules['pyautogui'] = MagicMock()
sys.modules['playsound'] = MagicMock()
sys.modules['eel'] = MagicMock()
sys.modules['pywhatkit'] = MagicMock()
sys.modules['engine.command'] = MagicMock()
sys.modules['pvporcupine'] = MagicMock()
sys.modules['pyaudio'] = MagicMock()
sys.modules['hugchat'] = MagicMock()
sys.modules['google'] = MagicMock()
sys.modules['google.generativeai'] = MagicMock()
sys.modules['markdown2'] = MagicMock()
sys.modules['bs4'] = MagicMock()

import engine.features

# Mock os.startfile for non-Windows environments
if not hasattr(os, 'startfile'):
    os.startfile = MagicMock()

class TestWhatsAppSecurity(unittest.TestCase):

    @patch('engine.features.webbrowser.open')
    @patch('engine.features.os.startfile')
    @patch('engine.features.time.sleep')
    @patch('engine.features.pyautogui.hotkey')
    def test_whatsapp_command_injection_mitigated(self, mock_hotkey, mock_sleep, mock_startfile, mock_webbrowser):
        with patch('engine.features.speak') as mock_speak:
            # Using a payload that would typically be dangerous in shell=True
            mobile_no = "+1234567890"
            message = 'hello" & calc.exe & "'
            flag = "message"
            name = "testuser"

            engine.features.whatsApp(mobile_no, message, flag, name)

            # Ensure startfile or webbrowser was called instead of subprocess.run with shell=True
            # Check that startfile was called twice with the correctly constructed URL
            expected_url = f"whatsapp://send?phone={mobile_no}&text=hello%22%20%26%20calc.exe%20%26%20%22"
            mock_startfile.assert_any_call(expected_url)
            self.assertEqual(mock_startfile.call_count, 2)
            mock_webbrowser.assert_not_called()

    @patch('engine.features.webbrowser.open')
    @patch('engine.features.os.startfile', side_effect=Exception("Not found"))
    @patch('engine.features.time.sleep')
    @patch('engine.features.pyautogui.hotkey')
    def test_whatsapp_fallback_webbrowser(self, mock_hotkey, mock_sleep, mock_startfile, mock_webbrowser):
        with patch('engine.features.speak') as mock_speak:
            mobile_no = "+1234567890"
            message = "hello"
            flag = "message"
            name = "testuser"

            engine.features.whatsApp(mobile_no, message, flag, name)

            # Check that fallback works
            expected_url = f"whatsapp://send?phone={mobile_no}&text=hello"
            mock_webbrowser.assert_any_call(expected_url)
            self.assertEqual(mock_webbrowser.call_count, 2)

if __name__ == '__main__':
    unittest.main()
