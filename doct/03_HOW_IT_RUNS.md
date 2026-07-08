# HOW IT RUNS

## 1. Entry Point
The journey of Jarvis starts at **`Start.bat`** (for Windows users) or the root **`main.py`**. 
*   **`Start.bat`**: The recommended way to run. It handles the virtual environment and dependency checks before launching the code.
*   **`main.py`**: A simple Python wrapper that adds the `src` folder to your system path and calls the internal `start()` function.

---

## 2. Step-by-Step Execution Flow
1.  **Environment Check**: `Start.bat` checks if `.venv-win` exists. If not, it creates it and installs the core libraries.
2.  **Launcher Activation**: The script calls `scripts/runtime/run.py`, which acts as the "Pre-flight Check."
3.  **AI Backend Verification**: Jarvis checks if **Ollama** is running (required for local Gemma 4 models). If it's missing, it tries to auto-start it.
4.  **System Initialization**: The code enters `src/jarvis/main.py`. This is where directories (`logs/`, `data/`) are created if missing.
5.  **Eel Connection**: The Python backend "hooks" into the `src/jarvis/ui/web` folder to prepare the dashboard.
6.  **Plugin Registration**: The system scans the `plugins/` folder to see what skills (weather, system control, etc.) are available.
7.  **Background Services**: Wake-word detection (listening for "Jarvis") and the Proactive AI monitor start in separate threads so they don't block the UI.
8.  **UI Launch**: The browser window opens, and the Javascript frontend calls back to Python to say "I'm ready!"
9.  **Greeting**: Jarvis checks if Face Authentication is needed. Once verified, he greets you by name and starts the listening loop.

---

## 3. Major Function Calls

| Function | What Triggers It | What It Does | Returns / Produces |
| :--- | :--- | :--- | :--- |
| `_ensure_local_ai_backend()` | Runtime Launcher | Checks if Ollama service is active. | Starts Ollama process if enabled. |
| `initialize_plugins()` | `main.start()` | Scans the plugins directory and imports all classes. | A registry of usable skills. |
| `start_wake_word_detection()` | `main.start()` | Listens to the microphone for "Jarvis." | Triggers the mic-listening cycle. |
| `classify_intent()` | Any user voice/text | Sends user input to Gemma 4/Gemini. | A JSON command (e.g., `{"action": "volume_up"}`). |
| `execute_tool_action()` | `classify_intent` success | Calls the specific Python function for the action. | Physical system change (e.g., higher volume) + speech result. |

---

## 4. Error Handling Flow
*   **Initialization Errors**: If a core library (like `Eel`) is missing, the program raises a `RuntimeError` and stops with a clear instruction to install requirements.
*   **Hardware Failures**: If your camera or microphone is missing, Jarvis logs a `WARNING` but continues to run, allowing you to use keyboard input instead of voice.
*   **AI Failures (The Chain)**:
    1.  Try local **Ollama** first.
    2.  If Ollama fails (or is slow), try **Google Gemini** (Cloud).
    3.  If both fail, Jarvis defaults to a basic **"Chat" mode** or says "I'm having trouble connecting right now."
*   **Command Errors**: If a plugin crashes, Jarvis catches the exception, logs it to `logs/jarvis.log`, and speaks a polite error message: "Sorry, something went wrong with that request."

---

## 5. Environment Variables
These are stored in your `.env` file (or set via system) because they contain sensitive data or paths that vary between computers:
*   **`GEMINI_API_KEY`**: Your private key for Google AI. We never hardcode this for security reasons!
*   **`JARVIS_AI_MODEL`**: Controls if you want a local model (`gemma4`) or a cloud model (`gemini`).
*   **`JARVIS_VOICE_MODE`**: `ui` (faster, uses browser) or `offline` (private, uses local CPU).
*   **`JARVIS_PROXIMITY_ALERT`**: (Used by vision) To decide how sensitive the camera should be.

---

## 6. How to Run Locally (From Zero)
1.  **Install Python 3.10+**: Ensure it's added to your PATH.
2.  **Pull the Code**: Clone or download this repository.
3.  **Run `Start.bat`**: Double-click it. It will automatically:
    *   Create a virtual environment.
    *   Install all necessary dependencies.
    *   Check for Ollama.
4.  **Train Face (Optional)**: If you want security, run the face training script in `src/jarvis/auth/`.
5.  **Configure Keys**: Edit `src/jarvis/config.py` to add your `GEMINI_API_KEY`.

---

## 7. Adding a New Feature
1.  **Identify the Category**: Is it a physical action (Core) or a web-skill (Plugin)?
2.  **Create the File**: Go to `src/jarvis/plugins/builtin/` and create `your_feature.py`.
3.  **Inherit**: Make your class a subclass of `JarvisPlugin`.
4.  **Define Keywords**: Add words that trigger your feature (e.g., `["weather", "forecast"]`).
5.  **Implement `execute()`**: Write the Python logic for what should happen.
6.  **Update Intent Prompt**: (Optional) Add your new action to the `INTENT_PROMPT` in `src/jarvis/ai/intent.py` if you want the AI to handle complex phrasing for it.
