import os
import sys
import json
import queue
import sounddevice as sd
from vosk import Model, KaldiRecognizer

# Load the model
# We'll expect the model to be in the 'model' folder
MODEL_PATH = "data/models"

if not os.path.exists(MODEL_PATH):
    print(f"❌ Wake word model not found at {MODEL_PATH}")
    print("Please download it from https://alphacephei.com/vosk/models")
    sys.exit(1)

model = Model(MODEL_PATH)
rec = KaldiRecognizer(model, 16000)
q = queue.Queue()

def callback(indata, frames, time, status):
    """This is called by sounddevice for every audio chunk"""
    if status:
        print(status, file=sys.stderr)
    q.put(bytes(indata))

def listen_for_wake_word(keyword="jarvis", callback_function=None):
    """
    Background listener for the wake word.
    When 'keyword' is detected, 'callback_function' is called.
    """
    print(f"🎙️ Watching for wake word: '{keyword}'...")
    
    try:
        with sd.RawInputStream(samplerate=16000, blocksize=8000, dtype='int16',
                                channels=1, callback=callback):
            
            while True:
                data = q.get()
                if rec.AcceptWaveform(data):
                    result = json.loads(rec.Result())
                    text = result.get("text", "")
                    
                    if keyword in text.lower():
                        print(f"✨ Wake word '{keyword}' detected!")
                        if callback_function:
                            callback_function()
                        # Clear queue to avoid duplicate triggers
                        while not q.empty():
                            q.get()

    except Exception as e:
        print(f"❌ Wake word engine error: {e}")

if __name__ == "__main__":
    # Test wake word
    def on_trigger():
        print(">>> JARVIS ACTIVATED!")
    
    listen_for_wake_word("jarvis", on_trigger)
