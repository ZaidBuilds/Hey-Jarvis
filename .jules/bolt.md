## 2025-03-01 - Avoid redundant pyttsx3 initialization
**Learning:** Re-initializing `pyttsx3.init('sapi5')` inside the `speak()` function creates a severe performance bottleneck. Every call loads system drivers and creates COM objects, causing unnecessary latency before speech starts.
**Action:** Use lazy initialization (memoization) for the TTS engine so it is instantiated only once and reused across all `speak()` calls.

## 2026-06-27 - Pre-compile dangerous command regex patterns
**Learning:** Re-compiling regular expressions in hot-path functions like `_is_dangerous_command` and `_dangerous_match` adds unnecessary runtime overhead.
**Action:** Always pre-compile static regular expressions at the module level using `re.compile()` instead of using `re.search()` with raw strings inside hot-path functions or loops. Store patterns as tuples `(raw_pattern, compiled_pattern)` if both are needed to eliminate runtime `zip()` calls inside hot loops.
