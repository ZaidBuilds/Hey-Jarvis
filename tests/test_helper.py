import unittest
import unittest.mock
import sys
import os

# Add the project root to sys.path so we can import engine
sys.path.append(os.getcwd())
from engine import helper

class TestHelper(unittest.TestCase):

    @unittest.mock.patch('engine.helper.os.system')
    @unittest.mock.patch('engine.helper.time.sleep')
    def test_keyEvent(self, mock_sleep, mock_system):
        helper.keyEvent(4)
        mock_system.assert_called_with('adb shell input keyevent 4')
        mock_sleep.assert_called_with(0.3)

    @unittest.mock.patch('engine.helper.os.system')
    @unittest.mock.patch('engine.helper.time.sleep')
    def test_goback(self, mock_sleep, mock_system):
        helper.goback(4)
        # Verify batching: should be one call with all keycodes
        expected_command = 'adb shell input keyevent 4 4 4 4 4 4'
        mock_system.assert_called_with(expected_command)
        mock_sleep.assert_called_with(0.3)

    @unittest.mock.patch('engine.helper.os.system')
    @unittest.mock.patch('engine.helper.time.sleep')
    def test_tapEvents(self, mock_sleep, mock_system):
        helper.tapEvents(100, 200)
        mock_system.assert_called_with('adb shell input tap 100 200')
        mock_sleep.assert_called_with(0.3)

    @unittest.mock.patch('engine.helper.os.system')
    @unittest.mock.patch('engine.helper.time.sleep')
    def test_adbInput(self, mock_sleep, mock_system):
        helper.adbInput('hello')
        mock_system.assert_called_with('adb shell input text "hello"')
        mock_sleep.assert_called_with(0.3)

if __name__ == '__main__':
    unittest.main()
