## 2025-03-01 - Avoid redundant pyttsx3 initialization
**Learning:** Re-initializing `pyttsx3.init('sapi5')` inside the `speak()` function creates a severe performance bottleneck. Every call loads system drivers and creates COM objects, causing unnecessary latency before speech starts.
**Action:** Use lazy initialization (memoization) for the TTS engine so it is instantiated only once and reused across all `speak()` calls.

## 2026-05-09 - Avoid redundant genai.Client initialization
**Learning:** Instantiating `genai.Client` and `genai.GenerativeModel` multiple times across AI modules creates unnecessary network and processing latency on every request.
**Action:** Use global lazy-initialization caches (e.g., `_gemma_client_instance`) to ensure clients and models are only instantiated once and reused for all subsequent AI calls.
