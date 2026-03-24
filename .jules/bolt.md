## 2025-03-01 - Avoid redundant pyttsx3 initialization
**Learning:** Re-initializing `pyttsx3.init('sapi5')` inside the `speak()` function creates a severe performance bottleneck. Every call loads system drivers and creates COM objects, causing unnecessary latency before speech starts.
**Action:** Use lazy initialization (memoization) for the TTS engine so it is instantiated only once and reused across all `speak()` calls.

## 2025-03-01 - Avoid redundant Gemini GenerativeModel initialization
**Learning:** Re-initializing `genai.configure(api_key=LLM_KEY)` and `genai.GenerativeModel("gemini-2.5-flash")` inside the `geminai()` function creates a severe performance bottleneck. Every call re-configures the API and re-instantiates the model object, causing unnecessary latency before generating content.
**Action:** Use lazy initialization (memoization) for the Gemini model so it is instantiated and configured only once and reused across all `geminai()` calls.
