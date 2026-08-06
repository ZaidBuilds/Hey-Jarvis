## 2025-03-01 - Avoid redundant pyttsx3 initialization
**Learning:** Re-initializing `pyttsx3.init('sapi5')` inside the `speak()` function creates a severe performance bottleneck. Every call loads system drivers and creates COM objects, causing unnecessary latency before speech starts.
**Action:** Use lazy initialization (memoization) for the TTS engine so it is instantiated only once and reused across all `speak()` calls.

## 2025-03-02 - Pre-compiling Regex in Hot Paths
**Learning:** Re-compiling regular expressions inside hot-path functions (like `_is_dangerous_command` and `_dangerous_match` which iterate over multiple patterns) introduces unnecessary overhead and reduces performance (~30-50% slower).
**Action:** Always pre-compile static regex patterns at the module level using `re.compile()` and iterate over the compiled objects instead of relying on `re.search()` with raw strings.
