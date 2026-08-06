## 2025-03-01 - Avoid redundant pyttsx3 initialization
**Learning:** Re-initializing `pyttsx3.init('sapi5')` inside the `speak()` function creates a severe performance bottleneck. Every call loads system drivers and creates COM objects, causing unnecessary latency before speech starts.
**Action:** Use lazy initialization (memoization) for the TTS engine so it is instantiated only once and reused across all `speak()` calls.
## 2025-03-02 - Eliminate Redundant GenAI Client Initializations
**Learning:** Instantiating `genai.Client` and `genai.GenerativeModel` inside functions called repeatedly (like chat loops) incurs a heavy latency penalty (~90ms per call) because it reconfigures API state and loads underlying model definitions from the SDK.
**Action:** Use global variables to lazily initialize the `genai` clients on the first invocation and reuse the cached instances for all subsequent calls.

## 2025-03-02 - Eliminate Loop Overhead in PyAutoGUI Calls
**Learning:** Executing a Python `for` loop to repeatedly call `pyautogui.hotkey('tab')` incurs significant overhead. Since `pyautogui` often inserts a `PAUSE` delay after each function call, making N separate calls compounds that delay.
**Action:** Replace `for i in range(N): pyautogui.hotkey(key)` loops with a single `pyautogui.press(key, presses=N)` call to bypass repetitive function call overheads and cumulative pauses.
