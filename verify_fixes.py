import sys
import os

# Create a mock for playsound and pyaudio to avoid dependencies issues during import
sys.modules['playsound'] = type('playsound', (), {'playsound': lambda x: None})
sys.modules['pyaudio'] = type('pyaudio', (), {})
sys.modules['pyautogui'] = type('pyautogui', (), {})
sys.modules['pywhatkit'] = type('pywhatkit', (), {'playonyt': lambda x: None})
sys.modules['eel'] = type('eel', (), {'expose': lambda f: f, 'displaySysCommand': lambda x: None, 'displayWebCommand': lambda x: None, 'displayPhoneBookCommand': lambda x: None, 'getData': lambda x: None, 'DisplayMessage': lambda x: None, 'receiverText': lambda x: None})
sys.modules['pyttsx3'] = type('pyttsx3', (), {'init': lambda *args, **kwargs: type('pyttsx3_engine', (), {'say': lambda self, x: None, 'runAndWait': lambda self: None, 'getProperty': lambda self, x: [type('voice', (), {'id': 1})()], 'setProperty': lambda self, x, y: None})()})
sys.modules['speech_recognition'] = type('speech_recognition', (), {'Recognizer': lambda: type('recognizer', (), {'listen': lambda x, y: None, 'recognize_google': lambda x: ''})(), 'Microphone': lambda: type('Microphone', (), {'__enter__': lambda x: None, '__exit__': lambda x, y, z, w: None})()})
sys.modules['google'] = type('google', (), {'generativeai': type('genai', (), {'configure': lambda **kwargs: None, 'GenerativeModel': lambda x: type('model', (), {'generate_content': lambda x: type('response', (), {'text': ''})()})})})
sys.modules['google.generativeai'] = sys.modules['google'].generativeai
sys.modules['pvporcupine'] = type('pvporcupine', (), {})
sys.modules['markdown2'] = type('markdown2', (), {'markdown': lambda x: x})
sys.modules['bs4'] = type('bs4', (), {'BeautifulSoup': lambda x, y: type('soup', (), {'get_text': lambda: x})()})

# Now we can import from features
from engine.features import makeCall

def test_makeCall():
    import subprocess
    original_run = subprocess.run
    called_args = None
    called_kwargs = None

    def mock_run(args, **kwargs):
        nonlocal called_args, called_kwargs
        called_args = args
        called_kwargs = kwargs
        # return a mock process
        return type('CompletedProcess', (), {'returncode': 0, 'stdout': b'', 'stderr': b''})

    subprocess.run = mock_run

    # Injectable payload
    malicious_number = "1234567890 ; touch injected.txt"

    try:
        makeCall("Test User", malicious_number)

        # Verify that it uses the expected list format
        assert isinstance(called_args, list), "Should use a list for arguments to avoid shell injection"
        assert called_kwargs.get('shell') == False, "shell should be False"

        expected_arg = "tel:1234567890;touchinjected.txt"
        assert called_args[-1] == expected_arg, f"Expected {expected_arg}, got {called_args[-1]}"
        print("Success! makeCall argument validation passed. Shell injection mitigated.")

    finally:
        subprocess.run = original_run

if __name__ == '__main__':
    test_makeCall()
