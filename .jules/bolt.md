## 2025-03-01 - Avoid redundant pyttsx3 initialization
**Learning:** Re-initializing `pyttsx3.init('sapi5')` inside the `speak()` function creates a severe performance bottleneck. Every call loads system drivers and creates COM objects, causing unnecessary latency before speech starts.
**Action:** Use lazy initialization (memoization) for the TTS engine so it is instantiated only once and reused across all `speak()` calls.

## 2025-03-02 - Pre-compile Regex Patterns for Performance
**Learning:** Re-compiling regex patterns inside loops or frequently called functions (like command checks in `smart_tools.py` and `permissions.py`) creates measurable overhead, taking up ~50% more time than pre-compiled checks.
**Action:** Always pre-compile static regular expressions at the module level using `re.compile()` instead of using `re.search()` with raw strings inside hot-path functions.
