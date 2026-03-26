## 2025-03-01 - Avoid redundant pyttsx3 initialization
**Learning:** Re-initializing `pyttsx3.init('sapi5')` inside the `speak()` function creates a severe performance bottleneck. Every call loads system drivers and creates COM objects, causing unnecessary latency before speech starts.
**Action:** Use lazy initialization (memoization) for the TTS engine so it is instantiated only once and reused across all `speak()` calls.

## 2023-10-27 - Avoid redundant generative AI initialization
**Learning:** Calling `genai.configure(api_key=...)` and creating a new `genai.GenerativeModel(...)` on every single invocation inside the `geminai` function in `engine/features.py` introduces severe performance overhead. Redundant setup of API credentials and loading the model configuration slows down consecutive requests.
**Action:** Use a lazy-loaded global singleton (e.g., `_gemini_model`) so the API is configured and the GenerativeModel object is instantiated only once upon the first call, and reused thereafter.
