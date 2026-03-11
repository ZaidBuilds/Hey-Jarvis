## 2025-03-01 - Avoid redundant pyttsx3 initialization
**Learning:** Re-initializing `pyttsx3.init('sapi5')` inside the `speak()` function creates a severe performance bottleneck. Every call loads system drivers and creates COM objects, causing unnecessary latency before speech starts.
**Action:** Use lazy initialization (memoization) for the TTS engine so it is instantiated only once and reused across all `speak()` calls.

## 2025-03-11 - Avoid redundant Gemini model instantiation
**Learning:** Re-configuring the `google.generativeai` API key and re-instantiating the `GenerativeModel` inside the `geminai()` function on every invocation creates unnecessary API overhead and initialization latency.
**Action:** Use lazy initialization for the `GenerativeModel` so it is configured and instantiated only once globally, then reused across all subsequent `geminai()` queries.
