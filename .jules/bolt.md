## 2025-03-01 - Avoid redundant pyttsx3 initialization
**Learning:** Re-initializing `pyttsx3.init('sapi5')` inside the `speak()` function creates a severe performance bottleneck. Every call loads system drivers and creates COM objects, causing unnecessary latency before speech starts.
**Action:** Use lazy initialization (memoization) for the TTS engine so it is instantiated only once and reused across all `speak()` calls.
## 2025-03-02 - Pre-compile Regex Patterns in Hot Paths
**Learning:** Evaluating raw string patterns using `re.search()` inside lists or loops (like checking `_DANGEROUS_PATTERNS` in `_is_dangerous_command` and `_dangerous_match`) incurs significant overhead (~45-80% slower) due to recompilation or cache lookups within the `re` module. In `permissions.py`, this is executed on every command check.
**Action:** Always pre-compile static, frequently used regular expressions at the module level using `re.compile()` and use the compiled pattern's `.search()` or `.match()` methods.
