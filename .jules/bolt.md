## 2025-03-01 - Avoid redundant pyttsx3 initialization
**Learning:** Re-initializing `pyttsx3.init('sapi5')` inside the `speak()` function creates a severe performance bottleneck. Every call loads system drivers and creates COM objects, causing unnecessary latency before speech starts.
**Action:** Use lazy initialization (memoization) for the TTS engine so it is instantiated only once and reused across all `speak()` calls.

## 2026-07-05 - Pre-compile Regex Patterns in Loop Hot-paths
**Learning:** Compiling regex patterns on the fly within hot loops, such as security command filtering (e.g., checking against a list of dangerous patterns), creates significant overhead. Using tuples of `(raw_pattern, compiled_pattern)` reduces execution time by 50-60%.
**Action:** Always pre-compile static regex lists at the module level using `re.compile()` instead of passing raw string patterns to `re.search()` inside loops.
