## 2025-03-01 - Avoid redundant pyttsx3 initialization
**Learning:** Re-initializing `pyttsx3.init('sapi5')` inside the `speak()` function creates a severe performance bottleneck. Every call loads system drivers and creates COM objects, causing unnecessary latency before speech starts.
**Action:** Use lazy initialization (memoization) for the TTS engine so it is instantiated only once and reused across all `speak()` calls.

## 2025-03-01 - Avoid redundant hugchat.ChatBot initialization
**Learning:** Instantiating `hugchat.ChatBot` and starting a new conversation on every invocation of `chatBot()` causes a significant performance bottleneck due to redundant network latency and disk I/O (reading cookies).
**Action:** Use lazy initialization for the `ChatBot` instance and cache the conversation ID to reuse the same instance across multiple calls.
