## 2025-03-01 - Avoid redundant pyttsx3 initialization
**Learning:** Re-initializing `pyttsx3.init('sapi5')` inside the `speak()` function creates a severe performance bottleneck. Every call loads system drivers and creates COM objects, causing unnecessary latency before speech starts.
**Action:** Use lazy initialization (memoization) for the TTS engine so it is instantiated only once and reused across all `speak()` calls.

## 2025-03-05 - Avoid redundant Generative AI initialization
**Learning:** Initializing `google.generativeai.GenerativeModel("gemini-2.5-flash")` and configuring the API key inside the `geminai()` function creates an unnecessary performance bottleneck on each LLM call. Redundantly invoking initialization logic wastes resources and causes overhead.
**Action:** Use lazy initialization for AI models so they are configured and instantiated only once during the application's lifecycle, improving the latency for successive calls.
