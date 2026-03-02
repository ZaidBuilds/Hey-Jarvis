## 2024-03-02 - Cache pyttsx3 engine to prevent severe latency
**Learning:** Initializing the `pyttsx3` engine (e.g., `pyttsx3.init('sapi5')`) on every function call causes severe latency due to the repetitive loading of SAPI5 COM objects and drivers. This becomes a major performance bottleneck for text-to-speech features.
**Action:** When working with text-to-speech libraries like `pyttsx3`, use lazy initialization and cache the engine instance globally to reuse it across multiple function invocations.
