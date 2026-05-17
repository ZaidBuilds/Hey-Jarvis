## 2025-03-01 - Avoid redundant pyttsx3 initialization
**Learning:** Re-initializing `pyttsx3.init('sapi5')` inside the `speak()` function creates a severe performance bottleneck. Every call loads system drivers and creates COM objects, causing unnecessary latency before speech starts.
**Action:** Use lazy initialization (memoization) for the TTS engine so it is instantiated only once and reused across all `speak()` calls.

## 2025-03-01 - Pre-compile regex patterns for security checks
**Learning:** Dynamically compiling regex patterns inside validation loops (e.g., checking for dangerous commands in tools or permissions) creates measurable overhead, especially when checking many patterns and strings.
**Action:** Always pre-compile regex patterns at the module level using `re.compile()` and reuse the compiled pattern objects for searches to improve performance.
