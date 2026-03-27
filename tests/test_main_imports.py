import sys
import os
from unittest.mock import MagicMock

# Add parent directory to sys.path to find main.py and engine
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Mock dependencies
sys.modules['playsound'] = MagicMock()
sys.modules['eel'] = MagicMock()
sys.modules['pyaudio'] = MagicMock()
sys.modules['pyautogui'] = MagicMock()
sys.modules['pyttsx3'] = MagicMock()
sys.modules['speech_recognition'] = MagicMock()
sys.modules['pywhatkit'] = MagicMock()
sys.modules['markdown2'] = MagicMock()
sys.modules['bs4'] = MagicMock()
sys.modules['google'] = MagicMock()
sys.modules['google.generativeai'] = MagicMock()
sys.modules['hugchat'] = MagicMock()
sys.modules['pvporcupine'] = MagicMock()
sys.modules['cv2'] = MagicMock()
sys.modules['cv2.face'] = MagicMock()

# Mock sqlite3 to prevent db creation
sys.modules['sqlite3'] = MagicMock()

# Import main
import main

def verify():
    errors = []

    # Check if explicitly imported/used
    if not hasattr(main, 'playAssistantSound'):
        errors.append("playAssistantSound not found in main")

    if not hasattr(main, 'speak'):
        errors.append("speak not found in main")

    if not hasattr(main, 'subprocess'):
        errors.append("subprocess not found in main")

    # Check if star import artifacts are gone
    if hasattr(main, 'ASSISTANT_NAME'):
        errors.append("ASSISTANT_NAME found in main (star import still present?)")

    if hasattr(main, 'hotword'):
        errors.append("hotword found in main (star import still present?)")

    if errors:
        print("Verification failed:")
        for e in errors:
            print("- " + e)
        sys.exit(1)
    else:
        print("Verification passed!")
        sys.exit(0)

if __name__ == "__main__":
    verify()
