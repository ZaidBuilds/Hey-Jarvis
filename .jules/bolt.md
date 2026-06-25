## 2025-03-01 - Avoid redundant pyttsx3 initialization
**Learning:** Re-initializing `pyttsx3.init('sapi5')` inside the `speak()` function creates a severe performance bottleneck. Every call loads system drivers and creates COM objects, causing unnecessary latency before speech starts.
**Action:** Use lazy initialization (memoization) for the TTS engine so it is instantiated only once and reused across all `speak()` calls.

## 2025-03-01 - Avoid runtime regex compilation
**Learning:** Using `re.search()` with string patterns inside loops or frequently called functions creates a measurable overhead (~32-45%) due to runtime parsing and compilation.
**Action:** Always pre-compile static regular expressions at the module level using `re.compile()` for performance optimization.
