import sys
from unittest.mock import MagicMock, patch

# Mock modules that might not be available or shouldn't run in tests
sys.modules['pyautogui'] = MagicMock()
sys.modules['eel'] = MagicMock()
sys.modules['playsound'] = MagicMock()
sys.modules['pywhatkit'] = MagicMock()
sys.modules['pvporcupine'] = MagicMock()
sys.modules['pyaudio'] = MagicMock()
sys.modules['pyttsx3'] = MagicMock()
sys.modules['google'] = MagicMock()
sys.modules['google.generativeai'] = MagicMock()
sys.modules['bs4'] = MagicMock()
sys.modules['markdown2'] = MagicMock()
sys.modules['hugchat'] = MagicMock()
sys.modules['engine.command'] = MagicMock()
sys.modules['engine.config'] = MagicMock()

import engine.features as features

def test_geminai_lazy_init():
    # Set the constants expected by the function so replace() doesn't fail
    features.ASSISTANT_NAME = "jarvis"
    features.LLM_KEY = "test_key"

    # Reset the global model to test initialization
    features._gemini_model = None

    with patch('engine.features.genai.configure') as mock_configure, \
         patch('engine.features.genai.GenerativeModel') as mock_model, \
         patch('engine.features.markdown_to_text') as mock_markdown, \
         patch('engine.features.speak') as mock_speak:

         # Mock the generated response
         mock_response = MagicMock()
         mock_response.text = "Mocked Response"

         mock_instance = MagicMock()
         mock_instance.generate_content.return_value = mock_response
         mock_model.return_value = mock_instance

         mock_markdown.return_value = "Mocked Response Text"

         # First call - should initialize
         features.geminai("search test query 1")

         assert mock_configure.call_count == 1, f"Expected 1 configure call, got {mock_configure.call_count}"
         assert mock_model.call_count == 1, f"Expected 1 GenerativeModel call, got {mock_model.call_count}"
         assert mock_instance.generate_content.call_count == 1

         # Second call - should reuse the existing model
         features.geminai("search test query 2")

         assert mock_configure.call_count == 1, "genai.configure should not be called again"
         assert mock_model.call_count == 1, "genai.GenerativeModel should not be called again"
         assert mock_instance.generate_content.call_count == 2, "generate_content should be called again"

         print("Verification passed: Lazy initialization of geminai works successfully!")

if __name__ == "__main__":
    test_geminai_lazy_init()
