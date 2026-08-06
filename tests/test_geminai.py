
import sys
import unittest
from unittest.mock import MagicMock, patch

# Mock modules that might not be installed or have side effects
# We need to mock 'google' first, then 'google.generativeai'
sys.modules['google'] = MagicMock()
sys.modules['google.generativeai'] = MagicMock()

sys.modules['playsound'] = MagicMock()
sys.modules['eel'] = MagicMock()
sys.modules['pyaudio'] = MagicMock()
sys.modules['pyautogui'] = MagicMock()
sys.modules['pywhatkit'] = MagicMock()
sys.modules['pvporcupine'] = MagicMock()
sys.modules['hugchat'] = MagicMock()

# Mock engine modules to avoid complex dependencies
sys.modules['engine.command'] = MagicMock()
sys.modules['engine.helper'] = MagicMock()
sys.modules['engine.config'] = MagicMock() # Mock config too

# We need to mock sqlite3 before importing engine.features because it connects on import
with patch('sqlite3.connect') as mock_connect:
    # Set up the mock cursor
    mock_cursor = MagicMock()
    mock_connect.return_value.cursor.return_value = mock_cursor

    # Import the module under test
    from engine import features

class TestGeminai(unittest.TestCase):
    def setUp(self):
        # Reset mocks before each test
        features.genai = MagicMock()
        features.speak = MagicMock()
        features.markdown_to_text = MagicMock()
        features.LLM_KEY = "test_key"
        features.ASSISTANT_NAME = "jarvis"

    def test_geminai_success(self):
        # Setup
        query = "jarvis search tell me a joke"
        expected_response_text = "**Why did the scarecrow win an award?** Because he was outstanding in his field!"
        clean_text = "Why did the scarecrow win an award? Because he was outstanding in his field!"

        # Mock the GenerativeModel and its response
        mock_model = MagicMock()
        features.genai.GenerativeModel.return_value = mock_model

        mock_response = MagicMock()
        mock_response.text = expected_response_text
        mock_model.generate_content.return_value = mock_response

        features.markdown_to_text.return_value = clean_text

        # Execute
        features.geminai(query)

        # Verify
        # Check if genai was configured
        features.genai.configure.assert_called_with(api_key="test_key")

        # Check if model was initialized
        features.genai.GenerativeModel.assert_called_with("gemini-2.5-flash")

        # Check if generate_content was called with cleaned query
        # "jarvis search tell me a joke".replace("jarvis", "") -> " search tell me a joke"
        # " search tell me a joke".replace("search", "") -> "  tell me a joke"
        mock_model.generate_content.assert_called_with("  tell me a joke")

        # Check if markdown_to_text was called
        features.markdown_to_text.assert_called_with(expected_response_text)

        # Check if speak was called with the result
        features.speak.assert_called_with(clean_text)

    def test_geminai_exception(self):
        # Setup
        query = "hello"
        features.genai.configure.side_effect = Exception("API Error")

        # Execute
        # Should catch exception and print it, not raise
        features.geminai(query)

        # Verify
        features.speak.assert_not_called()

    def test_geminai_query_cleaning_case_sensitivity(self):
        # Setup
        query = "Jarvis search tell me a joke"
        # ASSISTANT_NAME is "jarvis" (lowercase)
        # So "Jarvis" remains. "search" is replaced.
        # Result: "Jarvis  tell me a joke"

        mock_model = MagicMock()
        features.genai.GenerativeModel.return_value = mock_model
        mock_response = MagicMock()
        mock_response.text = "response"
        mock_model.generate_content.return_value = mock_response
        features.markdown_to_text.return_value = "response"

        # Execute
        features.geminai(query)

        # Verify
        mock_model.generate_content.assert_called_with("Jarvis  tell me a joke")

    def test_geminai_generate_exception(self):
        # Setup
        query = "hello"
        mock_model = MagicMock()
        features.genai.GenerativeModel.return_value = mock_model
        mock_model.generate_content.side_effect = Exception("Generation Error")

        # Execute
        features.geminai(query)

        # Verify
        features.speak.assert_not_called()

if __name__ == '__main__':
    unittest.main()
