## 2025-03-01 - Avoid redundant pyttsx3 initialization
**Learning:** Re-initializing `pyttsx3.init('sapi5')` inside the `speak()` function creates a severe performance bottleneck. Every call loads system drivers and creates COM objects, causing unnecessary latency before speech starts.
**Action:** Use lazy initialization (memoization) for the TTS engine so it is instantiated only once and reused across all `speak()` calls.

## 2025-03-01 - Avoid redundant generativeai initialization
**Learning:** Re-initializing `genai.configure(api_key=LLM_KEY)` and `genai.GenerativeModel("gemini-2.5-flash")` on every invocation of `geminai` in `engine/features.py` creates a severe performance bottleneck. Every call involves configuring the API and re-instantiating the model, adding unnecessary latency before the request is sent.
**Action:** Use lazy initialization for the generativeai model using a global `_gemini_model` cache so it is configured and instantiated only once and reused across all `geminai()` calls.
