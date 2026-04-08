import sys
from unittest.mock import MagicMock, patch

sys.modules['pyttsx3'] = MagicMock()
sys.modules['eel'] = MagicMock()
sys.modules['playsound'] = MagicMock()
sys.modules['pyautogui'] = MagicMock()
sys.modules['google'] = MagicMock()
sys.modules['google.generativeai'] = MagicMock()
sys.modules['speech_recognition'] = MagicMock()
sys.modules['pywhatkit'] = MagicMock()
sys.modules['pvporcupine'] = MagicMock()
sys.modules['pyaudio'] = MagicMock()
sys.modules['hugchat'] = MagicMock()
sys.modules['markdown2'] = MagicMock()
sys.modules['bs4'] = MagicMock()

# Mock pyttsx3 init and engine
mock_engine = MagicMock()
# Give it some voices
mock_voice = MagicMock()
mock_voice.id = 'test_voice'
mock_engine.getProperty.return_value = [mock_voice, mock_voice]
sys.modules['pyttsx3'].init.return_value = mock_engine

# Mock engine.config constants
mock_config = MagicMock()
mock_config.ASSISTANT_NAME = "jarvis"
mock_config.LLM_KEY = "test_key"
sys.modules['engine.config'] = mock_config

from engine.features import makeCall

@patch("engine.features.subprocess.run")
def test_makeCall(mock_run):
    makeCall("Test", "12345")
    mock_run.assert_called_once()

    args, kwargs = mock_run.call_args
    # The first argument to subprocess.run should be a list
    assert isinstance(args[0], list), "Argument should be a list"
    assert args[0] == ['adb', 'shell', 'am', 'start', '-a', 'android.intent.action.CALL', '-d', 'tel:12345'], f"Unexpected args: {args[0]}"
    assert kwargs.get("shell") == False, "shell should be False"

    print("test_makeCall passed securely!")

if __name__ == "__main__":
    test_makeCall()
