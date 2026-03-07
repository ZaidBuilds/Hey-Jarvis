import unittest
from unittest.mock import patch
import engine.helper

class TestHelper(unittest.TestCase):
    @patch('os.system')
    @patch('time.sleep')
    def test_keyEvent(self, mock_sleep, mock_system):
        engine.helper.keyEvent(4)
        mock_system.assert_called_with('adb shell input keyevent 4')
        mock_sleep.assert_called_with(1)

    @patch('os.system')
    @patch('time.sleep')
    def test_tapEvents(self, mock_sleep, mock_system):
        engine.helper.tapEvents(100, 200)
        mock_system.assert_called_with('adb shell input tap 100 200')
        mock_sleep.assert_called_with(1)

    @patch('os.system')
    @patch('time.sleep')
    def test_adbInput(self, mock_sleep, mock_system):
        engine.helper.adbInput('hello')
        mock_system.assert_called_with('adb shell input text "hello"')
        mock_sleep.assert_called_with(1)

    @patch('os.system')
    @patch('time.sleep')
    def test_goback(self, mock_sleep, mock_system):
        engine.helper.goback(4)
        mock_system.assert_called_with('adb shell "input keyevent 4 && sleep 1 && input keyevent 4 && sleep 1 && input keyevent 4 && sleep 1 && input keyevent 4 && sleep 1 && input keyevent 4 && sleep 1 && input keyevent 4 && sleep 1"')

if __name__ == '__main__':
    unittest.main()
