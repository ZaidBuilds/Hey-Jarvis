import sys
from unittest.mock import MagicMock, patch

# Mock out required modules and functions before importing features
sys.modules['playsound'] = MagicMock()
sys.modules['eel'] = MagicMock()
sys.modules['pyautogui'] = MagicMock()
sys.modules['pywhatkit'] = MagicMock()
sys.modules['pvporcupine'] = MagicMock()
sys.modules['pyaudio'] = MagicMock()
sys.modules['hugchat'] = MagicMock()
sys.modules['google'] = MagicMock()
sys.modules['google.generativeai'] = MagicMock()
sys.modules['engine.command'] = MagicMock()
sys.modules['engine.config'] = MagicMock()
sys.modules['engine.config'].ASSISTANT_NAME = "Jarvis"
sys.modules['engine.config'].LLM_KEY = "test"
sys.modules['engine.helper'] = MagicMock()

import engine.features

@patch('subprocess.run')
@patch('engine.features.speak')
def test_makeCall(mock_speak, mock_subprocess_run):
    engine.features.makeCall("TestName", "123 456 7890")

    # Verify that it formats the phone number correctly by removing spaces
    mock_speak.assert_called_with("Calling TestName")

    # Verify subprocess.run was called with a list of arguments, rather than shell=True string
    mock_subprocess_run.assert_called_once_with(
        ["adb", "shell", "am", "start", "-a", "android.intent.action.CALL", "-d", "tel:1234567890"]
    )
    print("test_makeCall passed!")

if __name__ == "__main__":
    test_makeCall()
