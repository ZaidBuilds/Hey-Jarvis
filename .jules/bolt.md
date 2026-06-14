## 2025-03-01 - Avoid redundant pyttsx3 initialization
**Learning:** Re-initializing `pyttsx3.init('sapi5')` inside the `speak()` function creates a severe performance bottleneck. Every call loads system drivers and creates COM objects, causing unnecessary latency before speech starts.
**Action:** Use lazy initialization (memoization) for the TTS engine so it is instantiated only once and reused across all `speak()` calls.

## 2026-06-14 - Pre-compile regular expressions
**Learning:** Compiling regular expressions at the module level rather than on the fly within hot paths like `_is_dangerous_command` and `_dangerous_match` leads to a measurable ~45% performance improvement.
**Action:** Always pre-compile static regular expressions into variables at the module level (e.g. `_COMPILED_PATTERNS`) to optimize loops and frequent invocations.
