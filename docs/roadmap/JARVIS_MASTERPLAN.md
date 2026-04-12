# 🧠 JARVIS MASTERPLAN — From Beginner to Professional AI Voice Assistant

## Author: Your Coding Mentor
## Student: Zaid
## Date: February 2026

---

# PART 1: UNDERSTANDING WHAT YOU HAVE RIGHT NOW

## 1.1 — The Big Picture

Your Jarvis is a **Voice-Controlled AI Assistant** that runs on your Windows laptop.
Think of it as 4 layers stacked on top of each other:

```
┌─────────────────────────────────────────────┐
│  LAYER 4: AI BRAIN (Ollama / Qwen 2.5)      │  ← Thinks and generates responses
├─────────────────────────────────────────────┤
│  LAYER 3: COMMAND ROUTER (command.py)        │  ← Decides WHAT to do with your words
├─────────────────────────────────────────────┤
│  LAYER 2: VOICE I/O (Browser + pyttsx3)      │  ← Ears (mic) + Mouth (speaker)
├─────────────────────────────────────────────┤
│  LAYER 1: UI SHELL (Eel + HTML/JS)           │  ← The face you see on screen
└─────────────────────────────────────────────┘
```

### How Data Flows (The Pipeline):

```
YOU SPEAK → Browser Mic (Web Speech API) → Text String
    ↓
Text String → allCommands() in Python
    ↓
allCommands() checks: Is it "open"? "youtube"? "send message"?
    ↓
If none match → ai_respond() → Sends to Ollama AI
    ↓
Ollama thinks → Returns text response
    ↓
speak() → pyttsx3 converts text to audio → YOUR SPEAKER
    ↓
Also updates the chat UI via eel.receiverText()
```

---

## 1.2 — Every File Explained

### `run.py` — The Ignition Key 🔑
```python
from main import start       # Import the start function from main.py

if __name__ == '__main__':    # Only runs when you execute this file directly
    print("🚀 Starting Jarvis...")
    start()                   # Calls the start() function to boot everything
```

**WHY IT EXISTS:** Every program needs an entry point. This is where Python begins.
`if __name__ == '__main__'` is a Python pattern — it means "only run this code
if this file is the one being executed, not if it's being imported by another file."

**WHAT HAPPENS IF REMOVED:** You'd have no way to start Jarvis.

---

### `main.py` — The Boot Sequence 🚀

```python
import os                    # For operating system operations (launching apps)
import subprocess            # For running external programs (device.bat)
import eel                   # The bridge between Python and your web UI

from engine.features import *   # Import ALL functions from features.py
from engine.command import *    # Import ALL functions from command.py
from engine.config import FACE_AUTH_ENABLED  # Import the setting
```

**WHAT IS EEL?**
Eel is a library that lets you build a desktop app using HTML/CSS/JS for the
frontend, but Python for the backend. It creates a local web server (localhost:8000)
and opens a browser window. The magic is `@eel.expose` — any Python function
with this decorator can be called from JavaScript, and vice versa.

```
Python (Backend)          ←— eel —→         JavaScript (Frontend)
speak("hello")                              eel.allCommands("hello")
@eel.expose                                 eel.expose(ShowHood)
def allCommands(msg)                        function ShowHood()
```

**THE BOOT SEQUENCE:**
```python
def start():
    eel.init("www")        # Tell Eel: "The frontend files are in the www/ folder"
    playAssistantSound()   # Play the startup sound (www/assets/audio/start_sound.mp3)

    @eel.expose            # Make this function callable from JavaScript
    def init():            # This runs when the web page loads (called by main.js line 3)
        # ... face auth or skip ...
        speak("Hello Sir, I am Jarvis. How can I help you?")
        eel.hideStart()    # Tell JavaScript to hide the loading screen
        playAssistantSound()

    # Launch Edge browser in "app mode" (no address bar, looks like a native app)
    os.system('start msedge.exe --app="http://localhost:8000/index.html"')

    # Start the Eel server — block=True means "keep running until browser closes"
    eel.start('index.html', mode=None, host='localhost', block=True)
```

**KEY CONCEPT — `block=True`:**
This is why your program stays alive. Without it, Python would execute start(),
launch the browser, and then immediately exit. `block=True` tells Eel:
"Keep this Python process alive as long as the browser window is open."

---

### `engine/config.py` — The Settings File ⚙️

```python
ASSISTANT_NAME = "jarvis"    # Used to filter out "jarvis" from your commands
AI_MODEL = "ollama"          # Which AI backend to use
OLLAMA_URL = "http://localhost:11434"   # Ollama runs a local HTTP API on port 11434
OLLAMA_MODEL = "qwen2.5-coder:1.5b"    # The specific model to use
FACE_AUTH_ENABLED = False    # Skip face auth for now
```

**WHY A SEPARATE CONFIG?**
This is a software engineering principle called **Separation of Concerns**.
You keep settings separate from logic so you can change them without
touching any code. Professional apps use .env files or config management
systems for this.

---

### `engine/command.py` — The Ears and Router 👂🧭

```python
def speak(text):
    """THE MOUTH — Converts text to spoken audio"""
    engine = pyttsx3.init('sapi5')   # Initialize Windows SAPI5 speech engine
    voices = engine.getProperty('voices')  # Get available voices
    engine.setProperty('voice', voices[0].id)  # Use first voice (usually male)
    engine.setProperty('rate', 174)     # Speaking speed (words per minute)
    eel.DisplayMessage(text)   # Show text on screen (Siri wave animation)
    engine.say(text)           # Queue the text for speaking
    eel.receiverText(text)     # Show text in chat window
    engine.runAndWait()        # Actually speak (blocks until done)
    engine.stop()              # Release the engine resources
```

**WHAT IS pyttsx3?**
"Python Text To Speech version 3" — it's an OFFLINE text-to-speech engine.
On Windows, it uses Microsoft's SAPI5 (Speech API version 5), which is
built into Windows. It doesn't need internet. The voice quality is basic
but fast and reliable.

**WHAT IS sapi5?**
It's Microsoft's speech engine built into Windows. When you hear Cortana
or Narrator speak, that's SAPI5. pyttsx3 hooks into it.

```python
@eel.expose
def allCommands(message=1):
    """THE BRAIN ROUTER — Decides what to do"""
    # message=1 means "no message" (default)
    # message="hello" means user typed or spoke "hello"

    query = str(message).strip().lower()  # Normalize: "  Hello  " → "hello"

    # ROUTING LOGIC (if/elif/else chain):
    if "open" in query:           # "open notepad" → open an app
        openCommand(query)
    elif "on youtube" in query:   # "play song on youtube" → play on YouTube
        PlayYoutube(query)
    elif "send message" in query: # Messaging flow
        ...
    else:                         # Everything else → ask the AI
        ai_respond(query)
```

**KEY CONCEPT — Command Routing:**
This is a simple version of what's called a "dispatcher" or "router" in
software engineering. Real voice assistants use NLU (Natural Language
Understanding) models to classify intents, but our if/elif chain works
for now. We'll upgrade this in the scaling phases.

---

### `engine/features.py` — The Muscles 💪

This is the biggest file. It contains all the ACTIONS Jarvis can perform.

**The AI Brain Section:**
```python
def _respond_ollama(query):
    """This is where the MAGIC happens — talking to your local AI"""

    # We're using Python's built-in urllib (no extra library needed)
    import urllib.request
    import json as json_lib

    # Ollama runs a REST API on localhost:11434
    # REST API = A way for programs to talk to each other over HTTP
    # It's the same protocol your browser uses to load websites

    payload = json_lib.dumps({       # Convert Python dict → JSON string
        "model": OLLAMA_MODEL,        # "qwen2.5-coder:1.5b"
        "messages": [                 # Chat format (like ChatGPT)
            {
                "role": "system",     # System prompt: tells AI WHO it is
                "content": "You are JARVIS..."
            },
            {
                "role": "user",       # Your actual question
                "content": query
            }
        ],
        "stream": False,              # Get complete response at once
        "options": {
            "temperature": 0.7,       # Creativity (0=robotic, 1=creative)
            "num_predict": 150        # Max tokens (words) in response
        }
    }).encode('utf-8')                # Convert to bytes for HTTP

    # Create HTTP request to Ollama's local API
    req = urllib.request.Request(
        f"{OLLAMA_URL}/api/chat",     # http://localhost:11434/api/chat
        data=payload,
        headers={'Content-Type': 'application/json'}
    )

    # Send request and get response
    with urllib.request.urlopen(req, timeout=30) as resp:
        result = json_lib.loads(resp.read().decode('utf-8'))

    # Extract the AI's response text
    response = result.get('message', {}).get('content', '').strip()
    speak(response)  # Speak it out loud!
```

**KEY CONCEPT — How Ollama Works:**
Ollama is a program that runs AI models on your computer. It loads the model
into RAM (and GPU if available), and exposes an HTTP API. When your code sends
a POST request to `localhost:11434/api/chat`, Ollama:
1. Receives your message
2. Feeds it through the neural network (Qwen 2.5)
3. Generates a response token by token
4. Returns the complete response as JSON

**WHAT IS A NEURAL NETWORK (Simply)?**
Imagine a massive spreadsheet with 1.5 BILLION numbers (that's the "1.5b" in
qwen2.5-coder:1.5b). Your question goes in as numbers, flows through layers
of math operations, and comes out as the next word. Then that word goes back
in, and it predicts the next word, and so on. That's how it "speaks."

---

### The Frontend Files (`www/`)

**`main.js`** — The User Interface Controller
- Handles button clicks (mic, send)
- Uses Web Speech API for voice input (browser's built-in mic)
- Sends text to Python via `eel.allCommands(message)`
- Displays chat messages

**`controller.js`** — Display Functions
- `DisplayMessage()` — Shows text in the Siri animation
- `senderText()` — Adds your message to chat (right side, blue)
- `receiverText()` — Adds Jarvis's reply to chat (left side, white)
- `ShowHood()` — Shows the idle animation (orb)
- `hideLoader()`, `hideFaceAuth()`, etc. — Screen transitions

**`script.js`** — The Particle Sphere Animation
- Pure math — creates the rotating 3D particle sphere you see on screen
- Uses HTML5 Canvas and trigonometry

**`style.css`** — Visual styling

---

# PART 2: CONCEPTS YOU MUST LEARN

## 2.1 — The 7 Pillars of Building an AI Assistant

### Pillar 1: Speech-to-Text (STT) — "The Ears"
**Current:** Web Speech API (browser-based, uses Google servers)
**Pro Level:** Whisper (OpenAI's open-source model, runs locally)
**What it does:** Converts audio waveforms → text string

### Pillar 2: Natural Language Understanding (NLU) — "The Brain's Decoder"
**Current:** Simple if/elif keyword matching
**Pro Level:** Intent classification using the LLM itself
**What it does:** Understands WHAT you want (intent) and extracts details (entities)

### Pillar 3: Large Language Model (LLM) — "The Brain"
**Current:** Qwen 2.5 Coder 1.5B via Ollama
**Pro Level:** Bigger models (7B, 13B) with conversation memory
**What it does:** Generates intelligent responses, reasons about tasks

### Pillar 4: Text-to-Speech (TTS) — "The Mouth"
**Current:** pyttsx3 (Windows SAPI5, robotic voice)
**Pro Level:** Coqui TTS, Piper, or Edge TTS (natural human voice)
**What it does:** Converts text → spoken audio

### Pillar 5: System Control — "The Hands"
**Current:** os.system(), os.startfile() for basic app launching
**Pro Level:** AI-generated Python code executed in sandbox
**What it does:** Controls your laptop (open apps, manage files, etc.)

### Pillar 6: Memory — "The Hippocampus"
**Current:** None (Jarvis forgets everything after each message)
**Pro Level:** Conversation history, user preferences, context window
**What it does:** Remembers what you talked about

### Pillar 7: Tool Use / Function Calling — "The Swiss Army Knife"
**Current:** Hardcoded if/elif routing
**Pro Level:** AI decides which function to call based on your request
**What it does:** AI dynamically chooses actions (search, calculate, etc.)

---

# PART 3: THE SCALING ROADMAP — 5 PHASES

## 📋 PHASE 1: VOICE QUALITY UPGRADE (Week 1)
**Goal:** Make Jarvis sound like a REAL person, not a robot

### What we'll do:
1. Replace pyttsx3 with **Edge TTS** (Microsoft's neural voice — FREE, sounds amazing)
2. Add **conversation memory** (Jarvis remembers what you said)
3. Better error handling

### Why Edge TTS?
pyttsx3 uses SAPI5 which sounds robotic. Edge TTS uses the same neural
voices as Microsoft Edge's "Read Aloud" feature — they sound nearly human.
And it's completely FREE with no API key.

### New skills you'll learn:
- Async programming (Edge TTS is async)
- Audio file handling (saving/playing .mp3 files)
- Conversation context management

---

## 📋 PHASE 2: LAPTOP CONTROL (Week 2)
**Goal:** Jarvis can control your laptop with voice commands

### What we'll do:
1. System commands: open/close apps, adjust volume, brightness
2. File management: create folders, find files, organize downloads
3. Browser automation: search Google, open specific websites
4. Window management: minimize, maximize, switch windows

### Tools:
- `subprocess` — Run any command line program
- `pyautogui` — Control mouse and keyboard
- `psutil` — System info (CPU, RAM, battery, processes)
- `os` / `shutil` — File operations
- `ctypes` — Windows API access (volume, brightness)

### How it works:
```
You: "Jarvis, close Chrome"
  → allCommands() detects "close" intent
  → Finds Chrome process using psutil
  → Kills the process
  → speak("Chrome has been closed, sir")
```

### New skills you'll learn:
- Process management
- Windows API interaction
- File system operations
- Security considerations (dangerous commands)

---

## 📋 PHASE 3: INTELLIGENT ROUTING with AI (Week 3-4)
**Goal:** Jarvis understands ANY command naturally, not just keywords

### What we'll do:
1. Replace if/elif chain with AI-powered intent classification
2. Implement "Function Calling" — AI decides which tool to use
3. Add a tool registry system (pluggable architecture)

### How Function Calling Works:
Instead of:
```python
if "open" in query:
    openCommand(query)
elif "youtube" in query:
    playYoutube(query)
```

We send the AI a list of available tools:
```python
tools = [
    {"name": "open_app", "description": "Opens an application", "params": ["app_name"]},
    {"name": "play_youtube", "description": "Plays a video on YouTube", "params": ["search_term"]},
    {"name": "control_volume", "description": "Changes system volume", "params": ["level"]},
    {"name": "search_web", "description": "Searches the internet", "params": ["query"]},
]
```

The AI reads your command AND the tool list, then decides:
```
You: "Turn the volume up to 80%"
AI thinks: "This matches control_volume tool with level=80"
AI returns: {"tool": "control_volume", "params": {"level": 80}}
Your code: Executes the volume change
```

### New skills you'll learn:
- Prompt engineering (crafting AI instructions)
- JSON parsing and structured output
- Plugin architecture design
- Error recovery and fallback logic

---
c
```python
conversation_history = [
    {"role": "system", "content": "You are JARVIS..."},
    {"role": "user", "content": "What's Python?"},
    {"role": "assistant", "content": "Python is a programming language..."},
    {"role": "user", "content": "Who created it?"},
    # AI sees the full conversation and understands "it" = Python
]
```

### New skills you'll learn:
- Context window management
- Vector embeddings (for RAG)
- Chunking and retrieval strategies
- Prompt chaining

---

## 📋 PHASE 5: PROFESSIONAL POLISH (Week 7-8)
**Goal:** Make it production-quality

### What we'll do:
1. **Whisper STT** — Local speech recognition (no internet needed)
2. **Wake word detection** — Say "Jarvis" to activate (using Vosk or custom model)
3. **Streaming responses** — Jarvis starts speaking before finishing thinking
4. **Beautiful new UI** — Modern, premium design
5. **Plugin system** — Easy to add new capabilities
6. **Logging and monitoring** — Track what Jarvis does

---

# PART 4: ARCHITECTURE DIAGRAM (Final Vision)

```
┌─────────────────────────────────────────────────────────────┐
│                    JARVIS SYSTEM v2.0                        │
│                                                             │
│  ┌──────────┐    ┌──────────┐    ┌──────────┐              │
│  │ Wake Word │───→│  STT     │───→│ Intent   │              │
│  │ Detector  │    │ (Whisper)│    │ Classifier│             │
│  │ "Jarvis!" │    │          │    │ (LLM)    │              │
│  └──────────┘    └──────────┘    └────┬─────┘              │
│                                       │                     │
│                    ┌──────────────────┤                     │
│                    ▼                  ▼                     │
│             ┌──────────┐      ┌──────────┐                 │
│             │ Tool      │      │ AI Chat  │                 │
│             │ Executor  │      │ (Ollama) │                 │
│             └────┬─────┘      └────┬─────┘                 │
│                  │                  │                       │
│    ┌─────────────┼──────────────────┤                      │
│    ▼             ▼                  ▼                       │
│ ┌──────┐  ┌──────────┐    ┌──────────────┐                │
│ │System│  │File/App  │    │ Conversation │                 │
│ │Control│ │Manager   │    │ Memory       │                 │
│ └──────┘  └──────────┘    └──────────────┘                │
│                                                             │
│                    ┌──────────┐                             │
│                    │   TTS    │                             │
│                    │(Edge TTS)│                             │
│                    └────┬─────┘                             │
│                         ▼                                   │
│                    🔊 Speaker                               │
└─────────────────────────────────────────────────────────────┘
```

---

# PART 5: IMPORTANT COMPUTER SCIENCE CONCEPTS

## 5.1 — Client-Server Architecture
Your Jarvis uses this pattern:
- **Server:** Python (Eel) running on localhost:8000
- **Client:** Edge browser showing the UI
- They communicate via WebSocket (real-time bidirectional connection)

## 5.2 — REST API
Ollama exposes a REST API. REST = Representational State Transfer.
It's a way for programs to talk to each other using HTTP:
- POST /api/chat → Send a message, get a response
- GET /api/tags → List available models

## 5.3 — Event-Driven Programming
Your frontend is event-driven:
- User clicks mic button → Event fires → Handler function runs
- User presses Enter → Event fires → Message sent to Python
This is how ALL GUIs work.

## 5.4 — Separation of Concerns
Your code is organized into files by responsibility:
- config.py → Settings (WHAT)
- command.py → Routing logic (WHERE)
- features.py → Actions (HOW)
- main.py → Startup (WHEN)

## 5.5 — Fallback Pattern
Your AI code tries Ollama first, then Groq, then Gemini.
This is called "graceful degradation" — if one thing fails,
try the next best option instead of crashing.

---

# PART 6: WHAT TO LEARN NEXT (Study Plan)

## Week 1: Python Fundamentals
- [ ] Decorators (@eel.expose — what does @ actually do?)
- [ ] Exception handling (try/except/finally)
- [ ] f-strings and string formatting
- [ ] JSON — reading, writing, parsing
- [ ] HTTP requests — how the internet works

## Week 2: System Programming
- [ ] subprocess module (running commands)
- [ ] os module (file operations)
- [ ] psutil (system monitoring)
- [ ] Threading vs Multiprocessing

## Week 3: AI/ML Basics
- [ ] What is a neural network? (Watch 3Blue1Brown's series)
- [ ] What are tokens? (How LLMs process text)
- [ ] What is a transformer? (The architecture behind GPT/Llama)
- [ ] Prompt engineering (how to talk to AI effectively)

## Week 4: Advanced Python
- [ ] Async/await (for Edge TTS)
- [ ] Websockets (how Eel communicates)
- [ ] Design patterns (Observer, Strategy, Factory)
- [ ] Virtual environments and dependency management

---

# READY TO START PHASE 1?

When you say "Let's go Phase 1", we will:
1. Add Edge TTS (beautiful voice)
2. Add conversation memory
3. Add basic laptop control (volume, apps, files)

Each step will be explained line by line, concept by concept.
You will UNDERSTAND, not just copy-paste. That's the deal. 🤝
