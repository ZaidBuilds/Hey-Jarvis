## 2025-03-01 - Avoid redundant pyttsx3 initialization
**Learning:** Re-initializing `pyttsx3.init('sapi5')` inside the `speak()` function creates a severe performance bottleneck. Every call loads system drivers and creates COM objects, causing unnecessary latency before speech starts.
**Action:** Use lazy initialization (memoization) for the TTS engine so it is instantiated only once and reused across all `speak()` calls.
## 2025-03-02 - Lazy load Google AI clients
**Learning:** Instantiating `genai.Client` and `genai.GenerativeModel` on every request introduces a latency penalty per AI request.
**Action:** Lazily initialize and cache `google.generativeai` and `google.genai` API clients globally at the module level to reduce overhead.
