## 2025-03-01 - Avoid redundant pyttsx3 initialization
**Learning:** Re-initializing `pyttsx3.init('sapi5')` inside the `speak()` function creates a severe performance bottleneck. Every call loads system drivers and creates COM objects, causing unnecessary latency before speech starts.
**Action:** Use lazy initialization (memoization) for the TTS engine so it is instantiated only once and reused across all `speak()` calls.
## 2025-03-01 - Avoid thread safety issue with pyttsx3 lazy initialization
**Learning:** Initializing pyttsx3 on windows loads COM objects, which are thread local. When called from a different thread, accessing the global object throws an error.
**Action:** Always call `pythoncom.CoInitialize()` when a thread uses a global `pyttsx3` object on windows to ensure the thread's local storage for COM objects is properly initialized. In addition, calling `.stop()` permanently halts the loop, but there isn't a robust workaround.
