# Jarvis Project Overview

## 1. What This Project Does
Jarvis is a multi-modal AI assistant designed for desktop automation and personal efficiency. It combines voice interaction, computer vision, and advanced AI reasoning to act as a unified "operating system" for your digital life. It can hear your voice, see through your webcam, control your applications, and perform deep research across the web.

## 2. Why It Exists (The Problem it Solves)
Most AI tools today are trapped inside a browser tab or a chat box. They can't interact with your physical environment or your local system files. Jarvis bridges this gap by creating an orchestration layer that connects Large Language Models (LLMs) directly to your mouse, keyboard, camera, and microphone. It solves the frustration of switching between multiple tools by providing a single, hands-free interface for complex digital tasks.

## 3. Tech Stack
*   **Python**: The "glue" and logic engine. Chosen for its massive ecosystem of AI and automation libraries.
*   **Eel (HTML/CSS/JS)**: Used to create the frontend dashboard. It allows a standard web interface to communicate directly with Python logic, providing a premium feel without the overhead of a full React/Node.js stack.
*   **Gemma 4 & Gemini (LLMs)**: The "brain." Uses Google's Gemma for local/offline reasoning (via Ollama) and Gemini for high-power cloud processing.
*   **Vosk & Whisper (STT)**: Speech-to-Text. Vosk provides instant offline recognition, while Whisper handle complex queries with high accuracy.
*   **Edge-TTS**: High-quality, natural-sounding Text-to-Speech synthesis from Microsoft.
*   **OpenCV & cvlib**: The "eyes." Used for face authentication and real-time object/person detection for security.
*   **PyAutoGUI**: The "hands." Enables Jarvis to move the mouse and type keys to automate desktop apps.
*   **MongoDB**: The "memory." Stores user profiles, logs, and persistent data across sessions.

## 4. Folder & File Structure
*   `src/jarvis/`: The main source code directory.
    *   `main.py`: The entry point. It initializes all components (UI, plugins, audio) and starts the engine.
    *   `core/`: The foundational architecture. Handles state management, the "brain" orchestrator, and security policies.
    *   `ai/`: Logic for understanding intent and talking to models (Gemini, Ollama).
    *   `audio/`: Manages the voice pipeline (listening for wake words and speaking back).
    *   `ui/`: Contains the web-based dashboard files (HTML, CSS, JS).
    *   `agents/`: Specialized AI "workers" that can perform multi-step tasks like deep research or coding.
    *   `plugins/`: Modular skills like checking weather, searching Wikipedia, or controlling system volume.
    *   `services/`: Communication bridges that link different systems (e.g., UI bridge, voice orchestrator).
*   `configs/`: Stores project-specific settings and agent manifests.
*   `data/`: Stores security snapshots, login tokens, and training data for face recognition.

## 5. Data Flow (Input to Output)
1.  **Capture**: You say "Jarvis" or press a hotkey. The microphone sends audio data to the **Audio Orchestrator**.
2.  **Transcription**: The audio is turned into text using **Vosk** (fast) or **Whisper** (accurate).
3.  **Intent Analysis**: The text is sent to the **Intent Classifier**. It determines if you are asking a question, wanting to open an app, or starting a research task.
4.  **Action Selection**: The **Brain** chooses the right tool. If you asked for weather, it calls the `weather` plugin. If you asked to research a topic, it launches a `Researcher Agent`.
5.  **Execution**: The chosen tool runs. This might involve an API call to a weather service or using **PyAutoGUI** to control your desktop.
6.  **Response Generation**: The result is passed to an **LLM** (like Gemini) to craft a human-like response.
7.  **Output**: The response is displayed on the **Dashboard** and spoken aloud via **Edge-TTS**.

## 6. External Services & APIs
*   **Google AI Studio (Gemini API)**: For advanced reasoning and large-scale knowledge.
*   **Ollama**: For running models locally without an internet connection.
*   **Microsoft Edge TTS API**: For generating human-sounding voice output.
*   **OpenWeather/Wikipedia**: Third-party APIs used by plugins to fetch real-time data.

## 7. What a Beginner Needs to Know
To understand this codebase, you should be comfortable with:
*   **Python Classes & Decorators**: The system uses a registry pattern for plugins and agents.
*   **Async/Await**: Vital for handling audio and UI events without freezing the program.
*   **Web Basics**: Understanding how Javascript in the browser talks to Python via WebSockets (Eel).
*   **LLM Prompting**: How to structure instructions to get useful JSON or text from an AI model.
