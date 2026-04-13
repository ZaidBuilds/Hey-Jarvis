## 2025-03-01 - Avoid redundant pyttsx3 initialization
**Learning:** Re-initializing `pyttsx3.init('sapi5')` inside the `speak()` function creates a severe performance bottleneck. Every call loads system drivers and creates COM objects, causing unnecessary latency before speech starts.
**Action:** Use lazy initialization (memoization) for the TTS engine so it is instantiated only once and reused across all `speak()` calls.
## 2024-05-18 - Lazy initialization of generative AI models
**Learning:** Re-instantiating `google.generativeai` models (`genai.Client` or `genai.GenerativeModel`) on every API invocation introduces significant execution overhead and latency.
**Action:** Use global cached instances to initialize AI clients only once. This lazy initialization drastically reduces execution time (from ~0.10s to ~0.05s over repeated calls in benchmarks).
