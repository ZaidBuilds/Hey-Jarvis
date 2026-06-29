## 2025-03-01 - Avoid redundant pyttsx3 initialization
**Learning:** Re-initializing `pyttsx3.init('sapi5')` inside the `speak()` function creates a severe performance bottleneck. Every call loads system drivers and creates COM objects, causing unnecessary latency before speech starts.
**Action:** Use lazy initialization (memoization) for the TTS engine so it is instantiated only once and reused across all `speak()` calls.

## 2025-03-01 - Avoid redundant Google AI client initialization
**Learning:** Re-initializing `genai.Client` and `google.generativeai.GenerativeModel` on every request introduces significant overhead (up to ~70ms latency penalty per AI request) which is a bottleneck in the hot path for tasks like intent classification and text generation.
**Action:** Use lazy initialization (memoization) via module-level global caching variables to instantiate the Google AI API clients only once and reuse them across multiple files.
