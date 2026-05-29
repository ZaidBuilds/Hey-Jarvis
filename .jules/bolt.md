## 2025-03-01 - Avoid redundant pyttsx3 initialization
**Learning:** Re-initializing `pyttsx3.init('sapi5')` inside the `speak()` function creates a severe performance bottleneck. Every call loads system drivers and creates COM objects, causing unnecessary latency before speech starts.
**Action:** Use lazy initialization (memoization) for the TTS engine so it is instantiated only once and reused across all `speak()` calls.
## 2025-03-02 - AI Client Caching
**Learning:** Instantiating `google.genai.Client` and `google.generativeai.GenerativeModel` inside request functions introduces a significant (~75-90ms and 1s respectively) initialization latency penalty per API call.
**Action:** Use lazy initialization (memoization) and module-level global caching for `genai.Client` and `GenerativeModel` to reuse the same instance across multiple AI requests.
