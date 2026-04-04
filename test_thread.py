import threading
from engine.command import speak

def test_speak():
    speak("test message")

t = threading.Thread(target=test_speak)
t.start()
t.join()
