## 2025-03-01 - Avoid redundant pyttsx3 initialization
**Learning:** Re-initializing `pyttsx3.init('sapi5')` inside the `speak()` function creates a severe performance bottleneck. Every call loads system drivers and creates COM objects, causing unnecessary latency before speech starts.
**Action:** Use lazy initialization (memoization) for the TTS engine so it is instantiated only once and reused across all `speak()` calls.
## 2025-03-01 - Avoid redundant hugchat.ChatBot initialization
**Learning:** Initializing `hugchat.ChatBot` and calling `new_conversation()` on every function invocation creates a severe performance bottleneck due to redundant file I/O (`cookies.json`), object instantiation, and multiple network calls.
**Action:** Use lazy initialization (memoization) for expensive API client objects and cache them globally (or at the class level) so they are instantiated only once and reused across subsequent calls.
