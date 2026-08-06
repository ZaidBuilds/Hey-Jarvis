## 2025-03-01 - Avoid redundant pyttsx3 initialization
**Learning:** Re-initializing `pyttsx3.init('sapi5')` inside the `speak()` function creates a severe performance bottleneck. Every call loads system drivers and creates COM objects, causing unnecessary latency before speech starts.
**Action:** Use lazy initialization (memoization) for the TTS engine so it is instantiated only once and reused across all `speak()` calls.
## 2025-03-01 - Avoid breaking pyttsx3 event loop
**Learning:** When caching a `pyttsx3` engine instance for reuse, you must not call `engine.stop()` after `engine.runAndWait()`. Doing so terminates the engine's event loop entirely, breaking any future attempts to generate speech with that same cached instance.
**Action:** When implementing lazy initialization or thread-local storage for `pyttsx3`, omit the `stop()` call and allow `runAndWait()` to yield control naturally.
