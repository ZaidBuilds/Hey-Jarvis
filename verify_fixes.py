import os
import sys

# Mock sys.modules for things that might fail import during testing
class MockModule:
    pass

class MockEel:
    def expose(self, func):
        return func

class MockPlaysound:
    def playsound(self, arg):
        pass

sys.modules['pyttsx3'] = MockModule()
sys.modules['pyautogui'] = MockModule()
sys.modules['pywhatkit'] = MockModule()
sys.modules['eel'] = MockEel()
sys.modules['playsound'] = MockPlaysound()
sys.modules['pyaudio'] = MockModule()
sys.modules['speech_recognition'] = MockModule()
sys.modules['pyttsx3'] = MockModule()
sys.modules['markdown2'] = MockModule()

class MockBS4:
    class BeautifulSoup:
        pass
sys.modules['bs4'] = MockBS4()

class MockGoogle:
    class generativeai:
        pass
sys.modules['google'] = MockGoogle()
sys.modules['google.generativeai'] = MockGoogle.generativeai()

class MockConfig:
    ASSISTANT_NAME = "jarvis"
    LLM_KEY = "test"
sys.modules['engine.config'] = MockConfig()

# We need to mock speak so it doesn't fail when called
def mock_speak(text):
    print(f"SPEAK MOCK: {text}")

import engine.command
engine.command.speak = mock_speak

from engine.features import openCommand

# Prepare the payload
test_file = "injected_test.txt"

# If the file exists, remove it first
if os.path.exists(test_file):
    os.remove(test_file)

# A typical command injection payload
payload = f"calc & echo 'injected' > {test_file}"

print(f"Testing command injection payload: {payload}")

try:
    openCommand(payload)
except Exception as e:
    print(f"Exception caught during openCommand: {e}")

# Check if the file was created (vulnerable)
if os.path.exists(test_file):
    print(f"VULNERABILITY DETECTED: {test_file} was created!")
    sys.exit(1)
else:
    print(f"SECURE: {test_file} was not created.")
    sys.exit(0)
