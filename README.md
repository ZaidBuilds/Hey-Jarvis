# 🤖 Jarvis AI Voice Assistant
Python voice-controlled system assistant integrating Wake-word detection and local script executors.

Status: 80% complete — PACKAGE

## 🚀 Features
*   **Wake-Word Activation**: Trigger voice listener via "Hey Jarvis".
*   **System Controls**: Control system volume, open local folders, and start apps.
*   **Productivity Tools**: Create tasks, set reminders, and check calendar agendas.

## 🛠️ Tech Stack
*   **Language**: Python 3.10+
*   **Voice Engines**: speech_recognition, pyttsx3, gTTS
*   **LLM Core**: OpenAI API, LangChain

## 🔮 What's Left to Ship
We need to optimize the text-to-speech feedback loop to minimize response latency and design a clean web configuration interface. This will simplify customizing wake-words and keybind actions.

## 📦 How to Run Locally
1.  Install requirements:
    ```bash
    pip install -r requirements.txt
    ```
2.  Start the voice bot:
    ```bash
    python main.py
    ```
