## 2025-03-01 - Avoid redundant pyttsx3 initialization
**Learning:** Re-initializing `pyttsx3.init('sapi5')` inside the `speak()` function creates a severe performance bottleneck. Every call loads system drivers and creates COM objects, causing unnecessary latency before speech starts.
**Action:** Use lazy initialization (memoization) for the TTS engine so it is instantiated only once and reused across all `speak()` calls.
## 2023-11-20 - Prevent main thread blocking by long-running UI automation
**Learning:** Running `time.sleep()` and UI automation (like `pyautogui`) directly in the main thread of desktop assistant functions (e.g., `whatsApp`) causes severe unresponsiveness, freezing the application until the automation finishes.
**Action:** Use `threading.Thread` to offload such blocking UI automation logic to a background worker, ensuring the main application remains responsive.
