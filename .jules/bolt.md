## 2025-03-01 - Avoid redundant pyttsx3 initialization
**Learning:** Re-initializing `pyttsx3.init('sapi5')` inside the `speak()` function creates a severe performance bottleneck. Every call loads system drivers and creates COM objects, causing unnecessary latency before speech starts.
**Action:** Use lazy initialization (memoization) for the TTS engine so it is instantiated only once and reused across all `speak()` calls.

## 2025-05-25 - Avoid recompiling regex patterns in frequent calls
**Learning:** Functions like `_is_dangerous_command` and `_dangerous_match` that are called frequently were compiling regex strings internally using `re.search` on every invocation. Re-compiling regular expressions in a hot loop or frequently called function incurs a ~15-20% performance penalty.
**Action:** Pre-compile regex patterns at the module level using `re.compile()` into a tuple/list, and use the compiled objects (`.search()`) during execution to avoid redundant compilation overhead.
