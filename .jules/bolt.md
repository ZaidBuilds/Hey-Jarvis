## 2025-03-01 - Avoid redundant pyttsx3 initialization
**Learning:** Re-initializing `pyttsx3.init('sapi5')` inside the `speak()` function creates a severe performance bottleneck. Every call loads system drivers and creates COM objects, causing unnecessary latency before speech starts.
**Action:** Use lazy initialization (memoization) for the TTS engine so it is instantiated only once and reused across all `speak()` calls.

## 2026-06-24 - Lazy Initialization of Google AI Clients
**Learning:** Re-initializing Google AI API clients (genai.Client and GenerativeModel) on every AI request causes a ~75-90ms latency penalty.
**Action:** Lazily initialize and reuse these clients/models using module-level global caches (e.g. `_gemma_client_instance` and `_gemini_model_instance`).
