## 2025-03-01 - Avoid redundant pyttsx3 initialization
**Learning:** Re-initializing `pyttsx3.init('sapi5')` inside the `speak()` function creates a severe performance bottleneck. Every call loads system drivers and creates COM objects, causing unnecessary latency before speech starts.
**Action:** Use lazy initialization (memoization) for the TTS engine so it is instantiated only once and reused across all `speak()` calls.
## 2023-10-27 - pyttsx3 sapi5 Threading Constraints
**Learning:** Windows COM objects used by pyttsx3 (`sapi5` driver) are strictly apartment-threaded. If the engine is cached globally and accessed by multiple threads, it will crash with a `pywintypes.com_error`.
**Action:** When optimizing `pyttsx3` initialization to avoid the severe performance penalty of re-initializing the engine, it must be cached per-thread (e.g., using `threading.local()`) rather than globally.
