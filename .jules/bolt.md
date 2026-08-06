## 2025-03-01 - Avoid redundant pyttsx3 initialization
**Learning:** Re-initializing `pyttsx3.init('sapi5')` inside the `speak()` function creates a severe performance bottleneck. Every call loads system drivers and creates COM objects, causing unnecessary latency before speech starts.
**Action:** Use lazy initialization (memoization) for the TTS engine so it is instantiated only once and reused across all `speak()` calls.
## 2024-05-18 - Pre-compiled Regex Patterns in Hot Paths
**Learning:** `re.search` with raw string patterns inside functions (like `_is_dangerous_command` in `smart_tools.py` and `_dangerous_match` in `permissions.py`) parses the pattern on every call, creating a performance bottleneck in hot paths. Even with Python's internal regex caching, compiling patterns into a tuple of `(raw_pattern, compiled_pattern)` at the module level is significantly faster.
**Action:** When working with static lists of regex patterns used in loops, pre-compile them at the module level using `re.compile()` and store them as tuples if the raw string is also needed, as this eliminates runtime compilation and `zip()` overhead.
