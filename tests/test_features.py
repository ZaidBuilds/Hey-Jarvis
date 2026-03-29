import unittest
from unittest.mock import MagicMock, patch
import sys

# Mock dependencies before importing engine.features
sys.modules['sqlite3'] = MagicMock()
sys.modules['playsound'] = MagicMock()
sys.modules['eel'] = MagicMock()
sys.modules['pyaudio'] = MagicMock()
sys.modules['pyautogui'] = MagicMock()
sys.modules['engine.command'] = MagicMock()
sys.modules['engine.config'] = MagicMock()
sys.modules['pywhatkit'] = MagicMock()
sys.modules['pvporcupine'] = MagicMock()
sys.modules['hugchat'] = MagicMock()
sys.modules['google'] = MagicMock()
sys.modules['google.generativeai'] = MagicMock()

# Mock engine.helper module
engine_helper_mock = MagicMock()
sys.modules['engine.helper'] = engine_helper_mock

# Setup return value for replace_spaces_with_percent_s
def mock_replace_spaces(s):
    return s.replace(' ', '%s')
engine_helper_mock.replace_spaces_with_percent_s.side_effect = mock_replace_spaces

# Now import the module under test
try:
    from engine import features
except ImportError:
    # Handle case where engine package structure might require sys.path hack if running from tests/
    import os
    sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
    from engine import features

class TestFeatures(unittest.TestCase):
    def setUp(self):
        # Reset mocks before each test
        engine_helper_mock.reset_mock()
        engine_helper_mock.replace_spaces_with_percent_s.side_effect = mock_replace_spaces
        features.speak = MagicMock()

    def test_sendMessage(self):
        message = "hello world"
        mobileNo = "123 456"
        name = "Test User"

        features.sendMessage(message, mobileNo, name)

        # Check replace_spaces_with_percent_s
        self.assertEqual(engine_helper_mock.replace_spaces_with_percent_s.call_count, 2)
        engine_helper_mock.replace_spaces_with_percent_s.assert_any_call(message)
        engine_helper_mock.replace_spaces_with_percent_s.assert_any_call(mobileNo)

        # Check speak
        features.speak.assert_any_call("sending message")
        features.speak.assert_any_call("message send successfully to " + name)

        # Check goback
        engine_helper_mock.goback.assert_called_with(4)

        # Check keyEvent
        engine_helper_mock.keyEvent.assert_called_with(3)

        # Check tapEvents
        self.assertEqual(engine_helper_mock.tapEvents.call_count, 5)

        # Check adbInput
        self.assertEqual(engine_helper_mock.adbInput.call_count, 2)
        engine_helper_mock.adbInput.assert_any_call("123%s456")
        engine_helper_mock.adbInput.assert_any_call("hello%sworld")

if __name__ == '__main__':
    unittest.main()
