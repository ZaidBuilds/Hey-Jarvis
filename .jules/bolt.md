## 2025-03-01 - Avoid redundant pyttsx3 initialization
**Learning:** Re-initializing `pyttsx3.init('sapi5')` inside the `speak()` function creates a severe performance bottleneck. Every call loads system drivers and creates COM objects, causing unnecessary latency before speech starts.
**Action:** Use lazy initialization (memoization) for the TTS engine so it is instantiated only once and reused across all `speak()` calls.
## 2026-07-02 - Pre-compile regex patterns for performance
**Learning:** Re-compiling regular expressions via `re.search(raw_string)` inside hot-path functions or loops creates significant runtime overhead (up to 30-50%).
**Action:** Always pre-compile static regular expressions at the module level using `re.compile()` and store them as tuples (e.g., `(raw_pattern, compiled_pattern)`) to eliminate redundant compilation and `zip()` calls during execution.
