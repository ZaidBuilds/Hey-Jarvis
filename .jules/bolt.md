## 2025-03-01 - Avoid redundant pyttsx3 initialization
**Learning:** Re-initializing `pyttsx3.init('sapi5')` inside the `speak()` function creates a severe performance bottleneck. Every call loads system drivers and creates COM objects, causing unnecessary latency before speech starts.
**Action:** Use lazy initialization (memoization) for the TTS engine so it is instantiated only once and reused across all `speak()` calls.
## 2025-03-01 - Avoid repeated pyautogui function calls
**Learning:** Python-level loops wrapping `pyautogui.hotkey` or `pyautogui.press` are performance bottlenecks because `pyautogui` injects a blocking `PAUSE` delay (default 0.1s) after every public function call. Calling the function N times incurs N * 0.1s of forced delay, regardless of the physical keyboard speed.
**Action:** Replace `for` loops of keystrokes with a single `pyautogui.press(key, presses=N)` call. This pushes the repetition into a single function call, applying the `PAUSE` delay only once at the end.
