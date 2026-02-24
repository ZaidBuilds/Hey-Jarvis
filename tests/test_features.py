import unittest
import sys
from unittest.mock import MagicMock, patch

# Mock all dependencies BEFORE importing engine.features
sys.modules['playsound'] = MagicMock()
sys.modules['eel'] = MagicMock()
sys.modules['pyautogui'] = MagicMock()
sys.modules['pywhatkit'] = MagicMock()
sys.modules['pvporcupine'] = MagicMock()
sys.modules['pyaudio'] = MagicMock()
sys.modules['hugchat'] = MagicMock()
sys.modules['google'] = MagicMock()
sys.modules['google.generativeai'] = MagicMock()

# Mock engine.command and its dependencies
sys.modules['engine.command'] = MagicMock()

# Mock engine.helper deps
sys.modules['markdown2'] = MagicMock()
sys.modules['bs4'] = MagicMock()

# Mock sqlite3
sys.modules['sqlite3'] = MagicMock()
sys.modules['engine.db'] = MagicMock()

# Import the module under test
from engine import features

class TestHotword(unittest.TestCase):
    def setUp(self):
        # Reset mocks
        features.pvporcupine.reset_mock()
        features.pyaudio.reset_mock()

    @patch('builtins.print')
    def test_hotword_keyboard_interrupt(self, mock_print):
        # Verify that KeyboardInterrupt is caught and cleanup happens

        mock_porcupine_create = features.pvporcupine.create
        mock_porcupine_instance = MagicMock()
        mock_porcupine_create.return_value = mock_porcupine_instance
        mock_porcupine_instance.frame_length = 512
        mock_porcupine_instance.sample_rate = 16000

        mock_pyaudio_cls = features.pyaudio.PyAudio
        mock_paud_instance = MagicMock()
        mock_pyaudio_cls.return_value = mock_paud_instance
        mock_stream = MagicMock()
        mock_paud_instance.open.return_value = mock_stream

        # Simulate KeyboardInterrupt during stream.read
        mock_stream.read.side_effect = KeyboardInterrupt

        # Call hotword
        features.hotword()

        # Verify cleanup
        mock_porcupine_instance.delete.assert_called_once()
        mock_stream.close.assert_called_once()
        mock_paud_instance.terminate.assert_called_once()

    @patch('builtins.print')
    def test_hotword_generic_exception(self, mock_print):
        # Verify that generic exceptions are caught and cleanup happens

        mock_porcupine_create = features.pvporcupine.create
        mock_porcupine_instance = MagicMock()
        mock_porcupine_create.return_value = mock_porcupine_instance
        mock_porcupine_instance.frame_length = 512

        mock_pyaudio_cls = features.pyaudio.PyAudio
        mock_paud_instance = MagicMock()
        mock_pyaudio_cls.return_value = mock_paud_instance
        mock_stream = MagicMock()
        mock_paud_instance.open.return_value = mock_stream

        # Simulate generic exception
        mock_stream.read.side_effect = RuntimeError("Something went wrong")

        # Call hotword
        features.hotword()

        # Verify cleanup
        mock_porcupine_instance.delete.assert_called_once()
        mock_stream.close.assert_called_once()
        mock_paud_instance.terminate.assert_called_once()

        # Verify logging
        mock_print.assert_any_call("Error in hotword detection: Something went wrong")

    @patch('engine.features.pyautogui')
    @patch('builtins.print')
    def test_hotword_success(self, mock_print, mock_pyautogui):
        # Verify that hotword detection works and calls pyautogui

        mock_porcupine_create = features.pvporcupine.create
        mock_porcupine_instance = MagicMock()
        mock_porcupine_create.return_value = mock_porcupine_instance
        mock_porcupine_instance.frame_length = 512
        mock_porcupine_instance.sample_rate = 16000

        # Mock process to return 0 (detected) once, then raise KeyboardInterrupt to stop loop
        # But wait, logic is: while True: keyword=read; unpack; process; if index>=0 ...
        # So we need mock_stream.read to work at least twice (once for success, once for interrupt)
        # OR we can make mock_porcupine_instance.process raise KeyboardInterrupt on second call.

        mock_porcupine_instance.process.side_effect = [0, KeyboardInterrupt]

        mock_pyaudio_cls = features.pyaudio.PyAudio
        mock_paud_instance = MagicMock()
        mock_pyaudio_cls.return_value = mock_paud_instance
        mock_stream = MagicMock()
        mock_paud_instance.open.return_value = mock_stream

        # Mock stream read to return dummy bytes
        # struct.unpack_from requires bytes of length frame_length * 2 (short is 2 bytes)
        frame_bytes = b'\x00' * (512 * 2)
        mock_stream.read.return_value = frame_bytes

        # Call hotword
        features.hotword()

        # Verify pyautogui calls
        mock_pyautogui.keyDown.assert_called_with("win")
        mock_pyautogui.press.assert_called_with("j")
        mock_pyautogui.keyUp.assert_called_with("win")

        # Verify cleanup
        mock_porcupine_instance.delete.assert_called_once()
        mock_stream.close.assert_called_once()
        mock_paud_instance.terminate.assert_called_once()
