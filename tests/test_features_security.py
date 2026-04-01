import unittest
import sys
from unittest.mock import MagicMock, patch

# Mock sys.modules first
sys.modules['playsound'] = MagicMock()
sys.modules['eel'] = MagicMock()
sys.modules['pyautogui'] = MagicMock()
sys.modules['pywhatkit'] = MagicMock()
sys.modules['pvporcupine'] = MagicMock()
sys.modules['pyaudio'] = MagicMock()
sys.modules['hugchat'] = MagicMock()
sys.modules['google'] = MagicMock()
sys.modules['google.generativeai'] = MagicMock()
sys.modules['sqlite3'] = MagicMock()

# Mock engine.helper to prevent import issues
sys.modules['engine.helper'] = MagicMock()
sys.modules['engine.command'] = MagicMock()
sys.modules['engine.config'] = MagicMock()
sys.modules['engine.config'].ASSISTANT_NAME = "Jarvis"

# Import features after mocking
from engine import features

class TestWhatsAppFix(unittest.TestCase):

    @patch('webbrowser.open')
    @patch('subprocess.run')
    @patch('time.sleep')
    @patch('pyautogui.hotkey')
    @patch('pyautogui.press')
    @patch('pyautogui.write')
    def test_fix_command_injection(self, mock_write, mock_press, mock_hotkey, mock_sleep, mock_subprocess_run, mock_webbrowser_open):

        malicious_mobile = '12345" & calc.exe & "'
        message = "Hello"
        flag = "message"
        name = "Victim"

        # Execute the fixed function
        features.whatsApp(malicious_mobile, message, flag, name)

        # 1. Verify subprocess.run is NOT called (or at least not with the malicious command)
        if mock_subprocess_run.called:
            args, kwargs = mock_subprocess_run.call_args
            command = args[0]
            if 'calc.exe' in command:
                self.fail("VULNERABILITY STILL EXISTS: subprocess.run called with malicious payload.")
            else:
                print(f"subprocess.run called with safe command: {command}")
        else:
            print("subprocess.run was NOT called. GOOD.")

        # 2. Verify webbrowser.open is called with sanitized URL
        if mock_webbrowser_open.called:
            args, kwargs = mock_webbrowser_open.call_args
            url = args[0]
            print(f"webbrowser.open called with: {url}")

            # Check sanitization
            # mobile_no should be stripped of malicious chars
            expected_mobile = "12345" # + is allowed but not present in input here except implicitly maybe?
            # Input was '12345" & calc.exe & "'
            # digits: 12345
            # +: none
            # So sanitized mobile should be '12345'

            if 'calc.exe' in url:
                self.fail("Sanitization failed: calc.exe found in URL passed to webbrowser.open")

            if 'phone=12345&' in url:
                print("Sanitization successful: Malicious characters removed from phone parameter.")
            else:
                 self.fail(f"Sanitization check failed. URL: {url}")

        else:
            self.fail("webbrowser.open was NOT called.")

if __name__ == '__main__':
    unittest.main()
