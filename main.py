import os
import eel
import time
from engine.features import playAssistantSound
from engine.command import speak
from engine.auth import recoganize
from engine.db import db
from engine.android import android

def start():
    # Initialize Database
    print("Initializing Database...")
    db.initialize()
    
    # Connect to Android (Optional, best effort)
    print("Connecting to Android...")
    try:
        if android.connect():
             print("Android connected")
        else:
             print("Android connection failed (check USB/TCPIP setup)")
    except Exception as e:
        print(f"Android connection error: {e}")

    eel.init("www")

    playAssistantSound()

    @eel.expose
    def init():
        eel.hideLoader()
        speak("Ready for Face Authentication")

        # Authenticate
        flag = recoganize.AuthenticateFace()

        if flag == 1:
            eel.hideFaceAuth()
            speak("Face Authentication Successful")
            eel.hideFaceAuthSuccess()
            speak("Hello, Welcome Sir, How can i Help You")
            eel.hideStart()
            playAssistantSound()
        else:
            speak("Face Authentication Fail")

    # Start Eel
    # Using mode='default' to use the system default browser.
    # mode='chrome' or 'edge' will try to launch those specifically in app mode.
    try:
        eel.start('index.html', mode='default', host='localhost', block=True)
    except Exception as e:
        print(f"Eel start error: {e}")
        # Fallback
        try:
             eel.start('index.html', mode=None, host='localhost', block=True)
        except Exception as e2:
             print(f"Eel fallback error: {e2}")

if __name__ == "__main__":
    start()
