import unittest
from unittest.mock import MagicMock, patch
import sys
import importlib

class TestCommand(unittest.TestCase):
    def setUp(self):
        # We need to force reload engine.command to ensure mocks are used
        if 'engine.command' in sys.modules:
            del sys.modules['engine.command']

        # Mock dependencies
        self.mock_pyttsx3 = MagicMock()
        self.mock_eel = MagicMock()
        self.mock_sr = MagicMock()

        # Setup the mock engine
        self.mock_engine_instance = MagicMock()
        self.mock_voice = MagicMock()
        self.mock_voice.id = 'voice_id'
        # Simulate voices property
        self.mock_engine_instance.getProperty.side_effect = lambda prop: [self.mock_voice] if prop == 'voices' else None

        self.mock_pyttsx3.init.return_value = self.mock_engine_instance

        # Apply patches
        self.patcher_pyttsx3 = patch.dict('sys.modules', {'pyttsx3': self.mock_pyttsx3})
        self.patcher_eel = patch.dict('sys.modules', {'eel': self.mock_eel})
        self.patcher_sr = patch.dict('sys.modules', {'speech_recognition': self.mock_sr})

        self.patcher_pyttsx3.start()
        self.patcher_eel.start()
        self.patcher_sr.start()

    def tearDown(self):
        self.patcher_pyttsx3.stop()
        self.patcher_eel.stop()
        self.patcher_sr.stop()

    def test_speak_functionality(self):
        import engine.command

        # Call speak
        engine.command.speak("Hello")

        # Verify functionality
        self.mock_eel.DisplayMessage.assert_called_with("Hello")
        self.mock_engine_instance.say.assert_called_with("Hello")
        self.mock_eel.receiverText.assert_called_with("Hello")
        self.mock_engine_instance.runAndWait.assert_called()

    def test_initialization_call_count(self):
        import engine.command

        # Verify init called once on import
        self.assertEqual(self.mock_pyttsx3.init.call_count, 1)

        # Call speak multiple times
        engine.command.speak("Hello")
        engine.command.speak("World")

        # Init should still be 1 (not called again)
        self.assertEqual(self.mock_pyttsx3.init.call_count, 1)

    def test_init_engine_failure(self):
        # Override mock to raise exception
        self.mock_pyttsx3.init.side_effect = Exception("Init failed")

        # Reload module
        if 'engine.command' in sys.modules:
            del sys.modules['engine.command']

        import engine.command

        # Verify tts_engine is None
        self.assertIsNone(engine.command.tts_engine)

        # Verify speak doesn't crash and handles None engine
        try:
            engine.command.speak("Hello")
        except Exception as e:
            self.fail(f"speak raised exception {e}")

        # Verify eel still called (UI update)
        self.mock_eel.DisplayMessage.assert_called_with("Hello")
        self.mock_eel.receiverText.assert_called_with("Hello")

if __name__ == '__main__':
    unittest.main()
