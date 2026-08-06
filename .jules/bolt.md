## 2025-03-01 - Avoid redundant pyttsx3 initialization
**Learning:** Re-initializing `pyttsx3.init('sapi5')` inside the `speak()` function creates a severe performance bottleneck. Every call loads system drivers and creates COM objects, causing unnecessary latency before speech starts.
**Action:** Use lazy initialization (memoization) for the TTS engine so it is instantiated only once and reused across all `speak()` calls.
## 2024-05-18 - [Optimize Regex Compilation in Hot Paths]
**Learning:** Uncompiled regular expressions (using `re.search()` instead of `pattern.search()`) evaluated within tight loops, such as `any()` checks against multiple blocklisted patterns in permission or safety filters (`_is_dangerous_command`, `_dangerous_match`), introduce significant performance overhead (~49%).
**Action:** Always pre-compile static regex patterns at the module level using `re.compile()` and map over the pre-compiled objects when checking against multiple patterns in hot paths to maximize execution speed.
