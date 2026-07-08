# JARVIS TECH STACK

## 1. Python (Core Engine)
*   **What it is**: A high-level, interpreted programming language known for its simple syntax and vast AI ecosystem.
*   **Job in Project**: The "Glue" and "Core Engine." It orchestrates every other technology, handles hardware signals, and runs the AI logic.
*   **Why chosen**: It has the best support for AI libraries (OpenCV, LLMs, STT) and allows for rapid development of complex automation scripts.
*   **Top 5 Concepts**: 
    1.  **Decorators (`@`)**: Used to "expose" functions to the Web UI.
    2.  **Multithreading**: Essential for listening to voice in the background while the UI is running.
    3.  **Classes/Inheritance**: Used for the modular Plugin and Agent system.
    4.  **Virtual Environments**: Keeping dependencies (like those in `requirements.txt`) isolated.
    5.  **Dunder Methods**: Used for clean initialization and behavior management.
*   **Analogy**: The Conductor of an orchestra. It doesn't play every instrument (library), but it tells every musician when to start and how to play.
*   **Where to see**: `src/jarvis/main.py` — The entire startup orchestration is written here.
*   **Docs**: [Python Documentation](https://docs.python.org/3/)

## 2. Eel (Python-JS Bridge)
*   **What it is**: A lightweight Python library for building simple GUI applications using Web technologies.
*   **Job in Project**: The "Bridge" between the Python back-end and the HTML/JS front-end dashboard.
*   **Why chosen**: Much faster to set up than traditional desktop frameworks like Qt, and allows for much prettier, modern-looking UIs.
*   **Top 5 Concepts**: 
    1.  **`eel.init()`**: Indexing the folder containing your web files.
    2.  **`eel.start()`**: Launching the browser window.
    3.  **Exposed functions**: Python functions that JS can call (and vice-versa).
    4.  **WebSockets**: The underlying communication protocol Eel uses to talk between Python and the browser.
    5.  **Offline-first**: Eel works without an internet connection by hosting a local server.
*   **Analogy**: A walkie-talkie connecting two people speaking different languages (Python and Javascript).
*   **Where to see**: `src/jarvis/services/ui_bridge.py` — Helper functions that send data to the JS dashboard.
*   **Docs**: [Eel Github](https://github.com/python-eel/Eel/)

## 3. Gemma 4 / Gemini (The Brain)
*   **What it is**: Advanced Large Language Models (LLMs) developed by Google.
*   **Job in Project**: The "Intelligence Layer." It classifies user intents (e.g., "dim the lights" → `brightness_down`) and handles conversational chat.
*   **Why chosen**: High performance, state-of-the-art reasoning, and flexible options for both local (Gemma) and cloud (Gemini) usage.
*   **Top 5 Concepts**: 
    1.  **Prompt Engineering**: Structuring instructions to get specific JSON outputs.
    2.  **Temperature**: Controlling how creative vs. predictable the AI is (low for commands, high for chat).
    3.  **Tokenization**: How the model represents and "reads" text.
    4.  **Context Window**: How much "memory" the AI has of the current conversation.
    5.  **Inference**: The actual process of the AI generating an answer.
*   **Analogy**: A genius professor who has read the entire internet and can translate your messy human requests into specific computer tasks.
*   **Where to see**: `src/jarvis/ai/intent.py` — Look for the `INTENT_PROMPT` constant.
*   **Docs**: [Google AI Studio Docs](https://ai.google.dev/docs)

## 4. Vosk (STT - Hearing)
*   **What it is**: An offline, multi-platform speech recognition toolkit.
*   **Job in Project**: "Hearing" the user. It transcribes audio from the microphone into text locally.
*   **Why chosen**: 100% private (no audio sent to the cloud) and works perfectly without internet.
*   **Top 5 Concepts**: 
    1.  **Acoustic Models**: Pre-trained files that help the computer recognize sounds.
    2.  **Sample Rate**: The quality of audio being sent to the model (usually 16kHz).
    3.  **Kaldi**: The high-power engine that Vosk is built on.
    4.  **Partial Results**: Real-time text generated while you are still speaking.
    5.  **Final Results**: The finished sentence generated once you stop talking.
*   **Analogy**: A court reporter who listens to proceedings and types out a transcript in real-time.
*   **Where to see**: `src/jarvis/audio/stt.py` — Look for `transcribe_microphone_vosk`.
*   **Docs**: [Vosk Documentation](https://alphacephei.com/vosk/)

## 5. Edge-TTS (TTS - Speaking)
*   **What it is**: A Python library that uses Microsoft Edge's online voice synthesis engine.
*   **Job in Project**: "Speaking" back to the user with high-quality, human-like AI voices.
*   **Why chosen**: It provides professional-grade voices (like 'Christopher' or 'Ava') for free, without needing expensive API subscriptions.
*   **Top 5 Concepts**: 
    1.  **Synthesis**: The process of generating artificial speech from text.
    2.  **Voice Rates**: Controlling how fast or slow Jarvis speaks.
    3.  **Pitch**: Changing the "emotion" or tone of the voice.
    4.  **Audio Streaming**: Playing the voice while it's still being generated.
    5.  **Communicate**: The main object used to send text to the synthesis engine.
*   **Analogy**: A professional voice actor standing by to read any script the computer gives them.
*   **Where to see**: `src/jarvis/audio/tts.py` — See the `speak` function.
*   **Docs**: [Edge-TTS Github](https://github.com/rany2/edge-tts)

## 6. OpenCV (Vision - Eyes)
*   **What it is**: A library of programming functions mainly aimed at real-time computer vision.
*   **Job in Project**: The "Eyes" of Jarvis. Used for Face Authentication and identifying objects or people through the webcam.
*   **Why chosen**: The industry standard for any project involving cameras, image processing, or face recognition.
*   **Top 5 Concepts**: 
    1.  **Haar Cascades**: Pre-made patterns used to find eyes, faces, and smiles.
    2.  **Frame Capture**: Reading a single image from a camera stream many times per second.
    3.  **Grayscale conversion**: Turning images black and white to make them easier for AI to "read."
    4.  **LBPH (Local Binary Patterns Histograms)**: The specific math used to recognize *which* face is appearing.
    5.  **Confidence Scores**: How sure the computer is that it's actually looking at "Zaid."
*   **Analogy**: A security guard looking at a monitor who is trained to recognize only authorized personnel.
*   **Where to see**: `src/jarvis/auth/face_auth.py` — Look for `cv2.VideoCapture(0)`.
*   **Docs**: [OpenCV Docs](https://docs.opencv.org/)

## 7. SQLite (Local Database)
*   **What it is**: A self-contained, serverless database engine.
*   **Job in Project**: "Long-term Memory." It stores contacts, app paths, and user preferences so they aren't lost when you restart.
*   **Why chosen**: Zero setup required. The entire database is just a single file (like `jarvis.db`) in your project folder.
*   **Top 5 Concepts**: 
    1.  **Tables**: Organised spreadsheets of data (e.g., a "contacts" table).
    2.  **SELECT Queries**: The way we "ask" the database for specific info.
    3.  **INSERT Queries**: Adding new memories or records.
    4.  **Cursors**: The "pointer" that moves through the database to read/write.
    5.  **Commits**: Saving your changes to the physical file.
*   **Analogy**: A smart filing cabinet where Jarvis files away important notes and contact info.
*   **Where to see**: `src/jarvis/database/db.py` — Where tables for commands and contacts are created.
*   **Docs**: [SQLite Documentation](https://www.sqlite.org/docs.html)

## 8. PyAutoGUI (Automation - Hands)
*   **What it is**: A module used to control the mouse and keyboard to automate interactions with other apps.
*   **Job in Project**: The "Hands" of Jarvis. It allows him to minimize windows, type into Word, or click buttons on your desktop.
*   **Why chosen**: It is very reliable for "Desktop Interaction" where there is no official API available.
*   **Top 5 Concepts**: 
    1.  **XY Coordinates**: Every pixel on your screen has an address (like a map).
    2.  **Hotkeys**: Simulating combinations like `Alt + Tab` or `Ctrl + S`.
    3.  **Fail-safe**: Moving the mouse to the top-left corner to immediately stop any runaway automation.
    4.  **Clicking/Typing**: Simulating physical human input.
    5.  **Screenshot matching**: Finding a specific button on the screen by its "look."
*   **Analogy**: A robot hand that reaches out and physically moves your mouse or types on your physical keyboard.
*   **Where to see**: `src/jarvis/core/automation.py` — General system control logic.
*   **Docs**: [PyAutoGUI Docs](https://pyautogui.readthedocs.io/)

---

## DEPENDENCY MAP

```mermaid
graph TD
    User([User Voice/Input]) -->|Audio| Vosk[Vosk STT]
    Vosk -->|Text| PythonCore[Python Core Engine]
    User -->|WebCam| OpenCV[OpenCV Vision]
    OpenCV -->|Identity| PythonCore
    
    PythonCore -->|Logic| Intent[Intent Classifier]
    Intent -->|Local AI| Ollama[Ollama / Gemma 4]
    Intent -->|Cloud AI| Gemini[Google AI / Gemini]
    
    PythonCore -->|Action| Automation[PyAutoGUI Automation]
    PythonCore -->|Data| DB[SQLite Database]
    PythonCore -->|UI Updates| Eel[Eel Bridge]
    Eel -->|Display| WebUI[HTML/CSS/JS Dashboard]
    
    PythonCore -->|Speech| TTS[Edge-TTS]
    TTS -->|Audio| User
```
