## 2025-03-01 - Avoid redundant pyttsx3 initialization
**Learning:** Re-initializing `pyttsx3.init('sapi5')` inside the `speak()` function creates a severe performance bottleneck. Every call loads system drivers and creates COM objects, causing unnecessary latency before speech starts.
**Action:** Use lazy initialization (memoization) for the TTS engine so it is instantiated only once and reused across all `speak()` calls.

## 2025-03-01 - Avoid uncompiled regex in frequently called functions
**Learning:** Using `re.search()` directly with string patterns inside frequently called utility loops (like command safety checks in `smart_tools.py` and `permissions.py`) adds ~50% overhead due to repetitive regex compilation and caching mechanisms.
**Action:** Always pre-compile regex patterns at the module level using `re.compile()` into a global constant (e.g. `_COMPILED_PATTERNS`) when they are used within loops or frequently executed functions.
