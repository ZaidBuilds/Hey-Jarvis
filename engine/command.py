import pyttsx3
import speech_recognition as sr
import eel
import time
import os

def speak(text):
    text = str(text)
    try:
        # Initialize engine. By default it uses the best driver available.
        # espeak on Linux, nsss on Mac, sapi5 on Windows.
        engine = pyttsx3.init()

        # Optional: Set rate
        engine.setProperty('rate', 174)

        # Optional: Set voice. This is platform dependent.
        # On Windows, voices[0] is usually male, voices[1] female.
        # On Linux (espeak), it might be different.
        # For production level, we should probably check os.name or just stick to default.
        # voices = engine.getProperty('voices')
        # if voices:
        #    engine.setProperty('voice', voices[0].id)

        eel.DisplayMessage(text)
        engine.say(text)
        eel.receiverText(text)
        engine.runAndWait()
    except Exception as e:
        print(f"Speech error: {e}")
        # Fallback to just displaying text if speech fails (e.g. no audio device)
        try:
            eel.DisplayMessage(text)
            eel.receiverText(text)
        except:
            pass


def takecommand():
    r = sr.Recognizer()

    try:
        with sr.Microphone() as source:
            print('listening....')
            eel.DisplayMessage('listening....')
            r.pause_threshold = 1
            r.adjust_for_ambient_noise(source)

            # Listen with timeout
            audio = r.listen(source, timeout=10, phrase_time_limit=6)
    except sr.WaitTimeoutError:
        print("Listening timed out")
        return ""
    except Exception as e:
        print(f"Microphone error: {e}")
        return ""

    try:
        print('recognizing')
        eel.DisplayMessage('recognizing....')
        # recognize_google requires internet
        query = r.recognize_google(audio, language='en-in')
        print(f"user said: {query}")
        eel.DisplayMessage(query)
        time.sleep(2)
    except sr.UnknownValueError:
        print("Could not understand audio")
        return ""
    except sr.RequestError as e:
        print(f"Could not request results from Google Speech Recognition service; {e}")
        return ""
    except Exception as e:
        print(f"Recognition error: {e}")
        return ""
    
    return query.lower()

@eel.expose
def allCommands(message=1):

    if message == 1:
        query = takecommand()
        print(query)
        eel.senderText(query)
    else:
        query = message
        eel.senderText(query)

    try:
        if not query:
             return

        query = query.lower()

        if "open" in query:
            from engine.features import openCommand
            openCommand(query)
        elif "on youtube" in query:
            from engine.features import PlayYoutube
            PlayYoutube(query)
        
        elif "send message" in query or "phone call" in query or "video call" in query:
            from engine.features import findContact, whatsApp, makeCall, sendMessage
            contact_no, name = findContact(query)
            if contact_no != 0:
                speak("Which mode you want to use whatsapp or mobile")
                preferance = takecommand()
                print(preferance)

                if "mobile" in preferance:
                    if "send message" in query or "send sms" in query: 
                        speak("what message to send")
                        message = takecommand()
                        sendMessage(message, contact_no, name)
                    elif "phone call" in query:
                        makeCall(name, contact_no)
                    else:
                        speak("please try again")
                elif "whatsapp" in preferance:
                    message = ""
                    if "send message" in query:
                        message = 'message'
                        speak("what message to send")
                        query = takecommand()
                                        
                    elif "phone call" in query:
                        message = 'call'
                    else:
                        message = 'video call'
                                        
                    whatsApp(contact_no, query, message, name)
        else:
            from engine.features import geminai
            geminai(query)
    except Exception as e:
        print(f"Command execution error: {e}")
    
    eel.ShowHood()
