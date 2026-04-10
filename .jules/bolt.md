## 2025-03-01 - Avoid redundant pyttsx3 initialization
**Learning:** Re-initializing `pyttsx3.init('sapi5')` inside the `speak()` function creates a severe performance bottleneck. Every call loads system drivers and creates COM objects, causing unnecessary latency before speech starts.
**Action:** Use lazy initialization (memoization) for the TTS engine so it is instantiated only once and reused across all `speak()` calls.
## 2025-03-01 - Redundant GenerativeModel Instantiation
**Learning:** Initializing `google.generativeai.GenerativeModel` and calling `genai.configure()` inside the `geminai()` function creates a performance bottleneck by redundantly repeating configuration and object creation on every LLM query.
**Action:** Use a global cache (`_gemini_model`) to instantiate the generative model only once (lazy initialization), avoiding overhead on subsequent calls.
