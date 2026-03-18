## 2025-03-01 - Avoid redundant pyttsx3 initialization
**Learning:** Re-initializing `pyttsx3.init('sapi5')` inside the `speak()` function creates a severe performance bottleneck. Every call loads system drivers and creates COM objects, causing unnecessary latency before speech starts.
**Action:** Use lazy initialization (memoization) for the TTS engine so it is instantiated only once and reused across all `speak()` calls.

## 2025-03-01 - Avoid redundant geminai model configuration and instantiation
**Learning:** Re-configuring `google.generativeai` with the API key and re-instantiating the GenerativeModel instance on every call in the `geminai` function creates unnecessary latency.
**Action:** Use lazy initialization for the `_gemini_model` globally so it is initialized once and reused for all subsequent function calls.
