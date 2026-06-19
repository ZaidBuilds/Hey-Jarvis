## 2025-03-01 - Avoid redundant pyttsx3 initialization
**Learning:** Re-initializing `pyttsx3.init('sapi5')` inside the `speak()` function creates a severe performance bottleneck. Every call loads system drivers and creates COM objects, causing unnecessary latency before speech starts.
**Action:** Use lazy initialization (memoization) for the TTS engine so it is instantiated only once and reused across all `speak()` calls.

## 2025-03-02 - Pre-compile Regexes
**Learning:** Using `re.search()` with uncompiled string patterns inside high-frequency loops (like checking dangerous command rules in `smart_tools.py` and `permissions.py`) can cause measurable overhead.
**Action:** Always pre-compile static regex lists at the module level using `re.compile()` to optimize the performance of hot-path functions.
