## 2025-03-01 - Avoid redundant pyttsx3 initialization
**Learning:** Re-initializing `pyttsx3.init('sapi5')` inside the `speak()` function creates a severe performance bottleneck. Every call loads system drivers and creates COM objects, causing unnecessary latency before speech starts.
**Action:** Use lazy initialization (memoization) for the TTS engine so it is instantiated only once and reused across all `speak()` calls.
## 2024-05-24 - [Lazy Load hugchat.ChatBot to Prevent Unnecessary I/O]
**Learning:** Instantiating external service clients (like `hugchat.ChatBot`) on every function call can cause severe latency spikes due to redundant network requests (e.g., creating a new conversation) and disk I/O (e.g., reading cookies from disk).
**Action:** Always look for opportunities to use global variables or singleton patterns to lazily cache client instances and session states across function invocations, particularly for stateful AI or network operations.
