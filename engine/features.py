import json
import os
import re
import time
import webbrowser
import struct
import subprocess
from urllib.parse import quote
import sqlite3

from playsound import playsound
import eel
import pyaudio
import pyautogui
import pywhatkit as kit

try:
    import pvporcupine
except ImportError:
    pvporcupine = None

try:
    from hugchat import hugchat
except ImportError:
    hugchat = None

import google.generativeai as genai

from engine.command import speak
from engine.config import ASSISTANT_NAME, LLM_KEY
from engine.helper import extract_yt_term, markdown_to_text, remove_words
from engine.db import db
from engine.android import android

@eel.expose
def playAssistantSound():
    music_dir = os.path.join("www", "assets", "audio", "start_sound.mp3")
    try:
        playsound(music_dir)
    except Exception as e:
        print(f"Error playing sound: {e}")

    
def openCommand(query):
    query = query.replace(ASSISTANT_NAME, "")
    query = query.replace("open", "")
    query = query.lower().strip()

    if query != "":
        try:
            # Check sys_command
            results = db.execute_query('SELECT path FROM sys_command WHERE name = ?', (query,), fetch_all=True)

            if results:
                speak("Opening " + query)
                path = results[0][0]
                if os.name == 'nt':
                    os.startfile(path)
                else:
                    # Linux/Mac fallback
                    subprocess.Popen(['xdg-open', path])
                return

            # Check web_command
            results = db.execute_query('SELECT url FROM web_command WHERE name = ?', (query,), fetch_all=True)

            if results:
                speak("Opening " + query)
                webbrowser.open(results[0][0])
                return

            # Fallback
            speak("Opening " + query)
            try:
                if os.name == 'nt':
                    os.system('start ' + query)
                else:
                    webbrowser.open(query)
            except:
                speak("not found")
        except Exception as e:
            speak("some thing went wrong")
            print(e)

       

def PlayYoutube(query):
    search_term = extract_yt_term(query)
    speak("Playing "+search_term+" on YouTube")
    kit.playonyt(search_term)


def hotword():
    if pvporcupine is None or pyaudio is None:
        print("pyaudio or pvporcupine not available, hotword detection disabled")
        return
    porcupine=None
    paud=None
    audio_stream=None
    try:
        # pre trained keywords    
        porcupine=pvporcupine.create(keywords=["jarvis","alexa"]) 
        paud=pyaudio.PyAudio()
        audio_stream=paud.open(rate=porcupine.sample_rate,channels=1,format=pyaudio.paInt16,input=True,frames_per_buffer=porcupine.frame_length)
        
        # loop for streaming
        while True:
            keyword=audio_stream.read(porcupine.frame_length, exception_on_overflow=False)
            keyword=struct.unpack_from("h"*porcupine.frame_length,keyword)

            # processing keyword comes from mic 
            keyword_index=porcupine.process(keyword)

            # checking first keyword detetcted for not
            if keyword_index>=0:
                print("hotword detected")

                # pressing shorcut key win+j
                if os.name == 'nt':
                    pyautogui.keyDown("win")
                    pyautogui.press("j")
                    time.sleep(2)
                    pyautogui.keyUp("win")
                else:
                    # Linux alternative? Maybe just trigger logic directly?
                    # For now, we print.
                    print("Hotword detected on Linux - no shortcut configured")
                
    except Exception as e:
        print(f"Hotword error: {e}")
    finally:
        if porcupine is not None:
            porcupine.delete()
        if audio_stream is not None:
            audio_stream.close()
        if paud is not None:
            paud.terminate()



# find contacts
def findContact(query):
    
    words_to_remove = [ASSISTANT_NAME, 'make', 'a', 'to', 'phone', 'call', 'send', 'message', 'wahtsapp', 'video']
    query = remove_words(query, words_to_remove).strip().lower()

    try:
        results = db.execute_query("SELECT mobile_no FROM contacts WHERE LOWER(name) LIKE ? OR LOWER(name) LIKE ?", ('%' + query + '%', query + '%'), fetch_all=True)

        if results:
            print(results[0][0])
            mobile_number_str = str(results[0][0])

            if not mobile_number_str.startswith('+91'):
                mobile_number_str = '+91' + mobile_number_str

            return mobile_number_str, query
        else:
            speak('not exist in contacts')
            return 0, 0
    except Exception as e:
        print(e)
        speak('not exist in contacts')
        return 0, 0
    
def whatsApp(mobile_no, message, flag, name):
    
    if flag == 'message':
        target_tab = 12
        jarvis_message = "message send successfully to "+name

    elif flag == 'call':
        target_tab = 7
        message = ''
        jarvis_message = "calling to "+name

    else:
        target_tab = 6
        message = ''
        jarvis_message = "staring video call with "+name


    # Encode the message for URL
    encoded_message = quote(message)
    print(encoded_message)
    # Construct the URL
    whatsapp_url = f"whatsapp://send?phone={mobile_no}&text={encoded_message}"

    # Construct the full command
    # This expects WhatsApp Desktop to be installed and registered to whatsapp:// protocol

    if os.name == 'nt':
        full_command = f'start "" "{whatsapp_url}"'
        subprocess.run(full_command, shell=True)
        time.sleep(5)
        subprocess.run(full_command, shell=True)
    else:
        # Linux
        subprocess.Popen(['xdg-open', whatsapp_url])
        time.sleep(5)
    
    pyautogui.hotkey('ctrl', 'f')

    for i in range(1, target_tab):
        pyautogui.hotkey('tab')

    pyautogui.hotkey('enter')
    speak(jarvis_message)

# chat bot 
def chatBot(query):
    if hugchat is None:
        speak("Hugchat not installed")
        return ""
    user_input = query.lower()
    cookie_path = os.path.join("engine", "cookies.json")
    try:
        chatbot = hugchat.ChatBot(cookie_path=cookie_path)
        id = chatbot.new_conversation()
        chatbot.change_conversation(id)
        response =  chatbot.chat(user_input)
        print(response)
        speak(response)
        return response
    except Exception as e:
        print(f"Chatbot error: {e}")
        return ""

# android automation

def makeCall(name, mobileNo):
    mobileNo = mobileNo.replace(" ", "")
    speak("Calling "+name)
    command = f'am start -a android.intent.action.CALL -d tel:{mobileNo}'
    android.shell(command)


# to send message
def sendMessage(message, mobileNo, name):
    speak("sending message")
    # Using Intent to open SMS app with body
    command = f'am start -a android.intent.action.SENDTO -d sms:{mobileNo} --es sms_body "{message}"'
    android.shell(command)
    # Optional: try to press send if we can guess the keycode or coordinate, but intent is safer.
    # Previous code used strict coordinates. We can assume ENTER might work if the cursor is in the text box.
    # android.keyevent(66) # ENTER
    speak("message opened for "+name)

def geminai(query):
    try:
        query = query.replace(ASSISTANT_NAME, "")
        query = query.replace("search", "")
        # Set your API key
        genai.configure(api_key=LLM_KEY)

        # Select a model
        model = genai.GenerativeModel("gemini-2.5-flash")

        # Generate a response
        response = model.generate_content(query)
        filter_text = markdown_to_text(response.text)
        speak(filter_text)
    except Exception as e:
        print("Error:", e)

# Settings Modal 

# Assistant name
@eel.expose
def assistantName():
    name = ASSISTANT_NAME
    return name


@eel.expose
def personalInfo():
    try:
        results = db.execute_query("SELECT * FROM info", fetch_one=True)
        if results:
            # We need to convert tuple to dict or handle as is?
            # JS expects JSON. The previous code did json.dumps(results[0]).
            # But results is a tuple. We need column names.
            # SQLite cursor doesn't return dict by default.
            # We can construct a dict.
            cols = ["name", "designation", "mobileno", "email", "city"]
            data = dict(zip(cols, results))
            jsonArr = json.dumps(data)
            eel.getData(jsonArr)
            return 1
        else:
             print("no data")
             return 0
    except Exception as e:
        print(f"Error fetching personal info: {e}")


@eel.expose
def updatePersonalInfo(name, designation, mobileno, email, city):
    try:
        count_result = db.execute_query("SELECT COUNT(*) FROM info", fetch_one=True)
        count = count_result[0] if count_result else 0

        if count > 0:
            # Update existing record
            db.execute_query(
                '''UPDATE info
                   SET name=?, designation=?, mobileno=?, email=?, city=?''',
                (name, designation, mobileno, email, city)
            )
        else:
            # Insert new record if no data exists
            db.execute_query(
                '''INSERT INTO info (name, designation, mobileno, email, city)
                   VALUES (?, ?, ?, ?, ?)''',
                (name, designation, mobileno, email, city)
            )

        personalInfo()
        return 1
    except Exception as e:
        print(f"Error updating personal info: {e}")
        return 0


@eel.expose
def displaySysCommand():
    try:
        results = db.execute_query("SELECT * FROM sys_command", fetch_all=True)
        # Convert list of tuples to list of dicts or list of lists
        # Previous code: json.dumps(results) which is list of lists
        jsonArr = json.dumps(results)
        eel.displaySysCommand(jsonArr)
        return 1
    except Exception as e:
        print(f"Error displaying sys commands: {e}")


@eel.expose
def deleteSysCommand(id):
    db.execute_query("DELETE FROM sys_command WHERE id = ?", (id,))


@eel.expose
def addSysCommand(key, value):
    db.execute_query(
        '''INSERT INTO sys_command (name, path) VALUES (?, ?)''', (key, value))


@eel.expose
def displayWebCommand():
    try:
        results = db.execute_query("SELECT * FROM web_command", fetch_all=True)
        jsonArr = json.dumps(results)
        eel.displayWebCommand(jsonArr)
        return 1
    except Exception as e:
        print(f"Error displaying web commands: {e}")


@eel.expose
def addWebCommand(key, value):
    db.execute_query(
        '''INSERT INTO web_command (name, url) VALUES (?, ?)''', (key, value))


@eel.expose
def deleteWebCommand(id):
    db.execute_query("DELETE FROM web_command WHERE Id = ?", (id,))


@eel.expose
def displayPhoneBookCommand():
    try:
        results = db.execute_query("SELECT * FROM contacts", fetch_all=True)
        jsonArr = json.dumps(results)
        eel.displayPhoneBookCommand(jsonArr)
        return 1
    except Exception as e:
        print(f"Error displaying phone book: {e}")


@eel.expose
def deletePhoneBookCommand(id):
    db.execute_query("DELETE FROM contacts WHERE Id = ?", (id,))


@eel.expose
def InsertContacts(Name, MobileNo, Email, City):
    db.execute_query(
        '''INSERT INTO contacts (name, mobile_no, email, address) VALUES (?, ?, ?, ?)''', (Name, MobileNo, Email, City))
