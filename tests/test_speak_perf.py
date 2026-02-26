import unittest
from unittest.mock import MagicMock, patch
import sys

class TestSpeakPerformance(unittest.TestCase):
    def setUp(self):
        # Create mocks for dependencies
        self.mock_pyttsx3 = MagicMock()
        self.mock_engine = MagicMock()
        self.mock_pyttsx3.init.return_value = self.mock_engine

        # Configure the mock engine to return voices
        mock_voice = MagicMock()
        mock_voice.id = 'voice_id'
        self.mock_engine.getProperty.return_value = [mock_voice]

        self.mock_sr = MagicMock()
        self.mock_eel = MagicMock()

        # Patch sys.modules to inject mocks
        self.patcher = patch.dict(sys.modules, {
            'pyttsx3': self.mock_pyttsx3,
            'speech_recognition': self.mock_sr,
            'eel': self.mock_eel
        })
        self.patcher.start()

        # Import the module under test AFTER patching
        # If it was already imported, reload it to pick up the mocks
        if 'engine.command' in sys.modules:
            del sys.modules['engine.command']
        import engine.command
        self.command_module = engine.command

    def tearDown(self):
        self.patcher.stop()

    def test_speak_init_called_once(self):
        """
        Test that pyttsx3.init is called only once when speak is called multiple times.
        This test is expected to fail with the original implementation.
        """
        # Call speak twice
        self.command_module.speak("Hello")
        self.command_module.speak("World")

        # Verify init call count
        # In the original code, this will be 2. In the optimized code, it should be 1.
        self.mock_pyttsx3.init.assert_called_once()

if __name__ == '__main__':
    unittest.main()
