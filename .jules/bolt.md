## 2025-03-01 - Avoid redundant pyttsx3 initialization
**Learning:** Re-initializing `pyttsx3.init('sapi5')` inside the `speak()` function creates a severe performance bottleneck. Every call loads system drivers and creates COM objects, causing unnecessary latency before speech starts.
**Action:** Use lazy initialization (memoization) for the TTS engine so it is instantiated only once and reused across all `speak()` calls.
## 2025-05-15 - Regex compilation
**Learning:** Re-evaluating `re.search` over lists/tuples of string regex patterns inside functions (such as `_is_dangerous_command` and `_dangerous_match`) adds significant loop overhead on execution paths since `re` caches only a limited number of items implicitly.
**Action:** Use pre-compiled regex objects (`re.compile(p)`) at the module level when performing frequent iterations over lists of patterns to improve check performance.
