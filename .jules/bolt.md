## 2025-03-01 - Avoid redundant pyttsx3 initialization
**Learning:** Re-initializing `pyttsx3.init('sapi5')` inside the `speak()` function creates a severe performance bottleneck. Every call loads system drivers and creates COM objects, causing unnecessary latency before speech starts.
**Action:** Use lazy initialization (memoization) for the TTS engine so it is instantiated only once and reused across all `speak()` calls.

## 2024-05-24 - [Regex Compilation in Hot Paths]
**Learning:** Calling `re.search()` with uncompiled static strings inside hot paths (e.g. `_is_dangerous_command` or loop-based filters) adds noticeable overhead. Pre-compiling static regular expressions at the module level with `re.compile()` reduces execution time by ~30-45%.
**Action:** Always pre-compile static regular expressions at the module level instead of repeatedly dynamically executing `re.search` inside hot path functions or loops.
