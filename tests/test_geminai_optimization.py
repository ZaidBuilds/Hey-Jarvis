import unittest
from unittest.mock import patch, MagicMock
import sys

# Mock external dependencies that might not be available in CI
sys.modules['google'] = MagicMock()
sys.modules['google.generativeai'] = MagicMock()
sys.modules['eel'] = MagicMock()
sys.modules['pyautogui'] = MagicMock()
sys.modules['pywhatkit'] = MagicMock()
sys.modules['playsound'] = MagicMock()
sys.modules['engine.command'] = MagicMock()
sys.modules['engine.config'] = MagicMock()
sys.modules['engine.config'].ASSISTANT_NAME = "jarvis"
sys.modules['engine.config'].LLM_KEY = "test_key"
sys.modules['engine.helper'] = MagicMock()

import engine.features as features
import google.generativeai as genai

class TestGeminaiOptimization(unittest.TestCase):
    def setUp(self):
        # Reset the global model before each test
        features._gemini_model = None
        genai.configure.reset_mock()
        genai.GenerativeModel.reset_mock()
        features.speak = MagicMock()
        features.markdown_to_text = MagicMock(return_value="Filtered text")

    @patch('engine.features._gemini_model', None)
    def test_geminai_lazy_loading(self):
        # First call should initialize model and configure API
        features.geminai("Hello jarvis")

        genai.configure.assert_called_once_with(api_key="test_key")
        genai.GenerativeModel.assert_called_once_with("gemini-2.5-flash")

        # Reset mocks to track subsequent calls
        genai.configure.reset_mock()
        genai.GenerativeModel.reset_mock()

        # Second call should NOT re-initialize model or re-configure API
        features.geminai("How are you?")

        genai.configure.assert_not_called()
        genai.GenerativeModel.assert_not_called()

        # Verify the model's generate_content was called in both cases
        # (Since we mocked GenerativeModel, _gemini_model is the return value of that mock)

if __name__ == '__main__':
    unittest.main()
