## 2025-03-01 - Avoid redundant pyttsx3 initialization
**Learning:** Re-initializing `pyttsx3.init('sapi5')` inside the `speak()` function creates a severe performance bottleneck. Every call loads system drivers and creates COM objects, causing unnecessary latency before speech starts.
**Action:** Use lazy initialization (memoization) for the TTS engine so it is instantiated only once and reused across all `speak()` calls.

## 2025-03-14 - Optimize geminai model initialization
**Learning:** In `engine/features.py`, configuring the Gemini API key and instantiating the model on every call creates a performance bottleneck.
**Action:** Use lazy initialization (memoization) for the `genai.GenerativeModel` so it is instantiated only once and reused across all subsequent `geminai()` calls.
