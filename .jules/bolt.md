## 2025-03-01 - Avoid redundant pyttsx3 initialization
**Learning:** Re-initializing `pyttsx3.init('sapi5')` inside the `speak()` function creates a severe performance bottleneck. Every call loads system drivers and creates COM objects, causing unnecessary latency before speech starts.
**Action:** Use lazy initialization (memoization) for the TTS engine so it is instantiated only once and reused across all `speak()` calls.
## 2026-04-16 - Avoid background threads for GUI automation
**Learning:** Offloading GUI automation (`pyautogui`) to a background thread (`daemon=True`) is a major anti-pattern. While it frees up the main thread, it allows subsequent commands to execute immediately. If those commands change window focus, the background `pyautogui` operations will type or click into the wrong window, leading to race conditions and dangerous behavior. Furthermore, if the script exits, daemon threads are killed prematurely.
**Action:** Do not use background threads for state-sensitive desktop GUI automation unless there is a robust window-locking/focus mechanism in place. Instead, optimize the GUI calls themselves (e.g., batching keystrokes via `press(keys, presses=n)`).
