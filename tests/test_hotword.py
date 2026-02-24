import sys
import unittest
from unittest.mock import MagicMock, patch
from io import StringIO
import os

# Add parent directory to sys.path to allow importing engine
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

# Mock dependencies
sys.modules["playsound"] = MagicMock()
sys.modules["eel"] = MagicMock()
sys.modules["pyaudio"] = MagicMock()
sys.modules["pvporcupine"] = MagicMock()
sys.modules["pyautogui"] = MagicMock()
sys.modules["pywhatkit"] = MagicMock()
sys.modules["hugchat"] = MagicMock()
sys.modules["google"] = MagicMock()
sys.modules["google.generativeai"] = MagicMock()
sys.modules["markdown2"] = MagicMock()
sys.modules["bs4"] = MagicMock()
sys.modules["webbrowser"] = MagicMock()
sys.modules["pyttsx3"] = MagicMock()
sys.modules["speech_recognition"] = MagicMock()
sys.modules["sqlite3"] = MagicMock()
sys.modules["engine.helper"] = MagicMock()

# Import features.py
from engine import features

class TestHotword(unittest.TestCase):
    def setUp(self):
        # Reset mocks
        if features.pvporcupine:
            features.pvporcupine.create.reset_mock()
        if features.pyaudio:
            features.pyaudio.PyAudio.reset_mock()

    @patch('sys.stdout', new_callable=StringIO)
    def test_hotword_cleanup_generic_exception(self, mock_stdout):
        # Setup mocks
        mock_porcupine = MagicMock()
        mock_paud = MagicMock()
        mock_stream = MagicMock()

        # Configure mocks
        features.pvporcupine.create.return_value = mock_porcupine
        features.pyaudio.PyAudio.return_value = mock_paud
        mock_paud.open.return_value = mock_stream

        # Scenario 1: Exception during loop
        mock_stream.read.side_effect = Exception("Generic Error")

        features.hotword()

        # Verify cleanup
        mock_porcupine.delete.assert_called()
        mock_stream.close.assert_called()
        mock_paud.terminate.assert_called()

        # Check output - currently expecting failure here because current code swallows exception
        # We want it to print the error
        self.assertIn("Generic Error", mock_stdout.getvalue())

    @patch('sys.stdout', new_callable=StringIO)
    def test_hotword_keyboard_interrupt(self, mock_stdout):
        # Setup mocks
        mock_porcupine = MagicMock()
        mock_paud = MagicMock()
        mock_stream = MagicMock()

        features.pvporcupine.create.return_value = mock_porcupine
        features.pyaudio.PyAudio.return_value = mock_paud
        mock_paud.open.return_value = mock_stream

        # Scenario 2: KeyboardInterrupt
        mock_stream.read.side_effect = KeyboardInterrupt

        features.hotword()

        # Verify cleanup
        mock_porcupine.delete.assert_called()
        mock_stream.close.assert_called()
        mock_paud.terminate.assert_called()

        # Check output - we want to see a message about stopping
        self.assertIn("stopped", mock_stdout.getvalue())

if __name__ == '__main__':
    unittest.main()
