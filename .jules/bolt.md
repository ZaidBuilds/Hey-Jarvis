## 2025-03-01 - Avoid redundant pyttsx3 initialization
**Learning:** Re-initializing `pyttsx3.init('sapi5')` inside the `speak()` function creates a severe performance bottleneck. Every call loads system drivers and creates COM objects, causing unnecessary latency before speech starts.
**Action:** Use lazy initialization (memoization) for the TTS engine so it is instantiated only once and reused across all `speak()` calls.

## 2025-03-02 - Lazy initialize Google generativeai/genai API clients
**Learning:** Re-initializing `genai.Client` or configuring `google.generativeai` on every request introduces a ~75-90ms latency penalty due to repeated authorization checks and module setup overhead.
**Action:** Use lazy initialization via module-level global caches (e.g., `_gemma_client_instance` and `_gemini_model_instance`) to instantiate the API clients and models once and reuse them across requests in files like `src/jarvis/ai/features.py`, `src/jarvis/ai/agentic_engine.py`, `src/jarvis/ai/intent.py`, and `src/jarvis/ai/streaming.py`.
