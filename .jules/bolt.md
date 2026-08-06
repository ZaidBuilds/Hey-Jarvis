## 2025-03-01 - Avoid redundant pyttsx3 initialization
**Learning:** Re-initializing `pyttsx3.init('sapi5')` inside the `speak()` function creates a severe performance bottleneck. Every call loads system drivers and creates COM objects, causing unnecessary latency before speech starts.
**Action:** Use lazy initialization (memoization) for the TTS engine so it is instantiated only once and reused across all `speak()` calls.
## 2024-05-18 - [Optimization] Pre-compile regex patterns

**Learning:** Pattern matching using uncompiled strings inside a hot loop (like checking dangerous commands or permissions on every tool execution) creates unnecessary overhead since Python must parse the string repeatedly, even when it is static.
**Action:** Always pre-compile static regular expressions at the module level using `re.compile(p)` before passing them to hot-path functions, especially when matching multiple patterns across lists.
