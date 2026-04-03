## 2025-03-01 - Avoid redundant pyttsx3 initialization
**Learning:** Re-initializing `pyttsx3.init('sapi5')` inside the `speak()` function creates a severe performance bottleneck. Every call loads system drivers and creates COM objects, causing unnecessary latency before speech starts.
**Action:** Use lazy initialization (memoization) for the TTS engine so it is instantiated only once and reused across all `speak()` calls.
## 2024-03-24 - [Avoid redundant AI client initializations and disk I/O]
**Learning:** Functions like `chatBot` and `geminai` were re-reading cookies from disk and creating entirely new conversations or resetting API configurations with every function invocation, causing major execution latency due to redundant disk I/O and network requests.
**Action:** Use global cache variables with lazy loading/initialization (e.g., `_gemini_model` and `get_gemini_model()`) to instantiate the objects once, retaining their session context for subsequent calls.
