import unittest
from unittest.mock import patch, MagicMock
import sys

# Mock modules to avoid side effects during imports
sys.modules['pyttsx3'] = MagicMock()
sys.modules['playsound'] = MagicMock()
sys.modules['eel'] = MagicMock()
sys.modules['pyautogui'] = MagicMock()
sys.modules['pywhatkit'] = MagicMock()
sys.modules['hugchat'] = MagicMock()
sys.modules['pvporcupine'] = MagicMock()

import engine.features

class TestGemini(unittest.TestCase):
    @patch('engine.features.genai')
    @patch('engine.features.speak')
    @patch('engine.features.markdown_to_text')
    def test_geminai_lazy_loading(self, mock_md, mock_speak, mock_genai):
        mock_model = MagicMock()
        mock_response = MagicMock()
        mock_response.text = "test response"
        mock_model.generate_content.return_value = mock_response
        mock_genai.GenerativeModel.return_value = mock_model
        mock_md.return_value = "test response"

        # Ensure _gemini_model is initially None
        engine.features._gemini_model = None

        # First call
        engine.features.geminai("search test query")

        # Verify configure and GenerativeModel were called
        mock_genai.configure.assert_called_once()
        mock_genai.GenerativeModel.assert_called_once_with("gemini-2.5-flash")
        mock_model.generate_content.assert_called_once()
        mock_speak.assert_called_once_with("test response")

        # Reset mocks
        mock_genai.configure.reset_mock()
        mock_genai.GenerativeModel.reset_mock()
        mock_model.generate_content.reset_mock()
        mock_speak.reset_mock()

        # Second call
        engine.features.geminai("search another query")

        # Verify configure and GenerativeModel were NOT called again
        mock_genai.configure.assert_not_called()
        mock_genai.GenerativeModel.assert_not_called()
        mock_model.generate_content.assert_called_once()
        mock_speak.assert_called_once_with("test response")

if __name__ == '__main__':
    unittest.main()
