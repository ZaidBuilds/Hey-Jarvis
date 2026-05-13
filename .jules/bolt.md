## 2025-03-01 - Avoid redundant pyttsx3 initialization
**Learning:** Re-initializing `pyttsx3.init('sapi5')` inside the `speak()` function creates a severe performance bottleneck. Every call loads system drivers and creates COM objects, causing unnecessary latency before speech starts.
**Action:** Use lazy initialization (memoization) for the TTS engine so it is instantiated only once and reused across all `speak()` calls.

## 2024-05-13 - [Pre-compile Regex for Hot Paths]
**Learning:** `re.search` inside hot path loops or frequent calls (like permission checking in `src/jarvis/tools/smart_tools.py` via `_is_dangerous_command`) causes repeated and slow compilations of pattern strings, adding overhead to tool execution.
**Action:** Always pre-compile `re.compile(pattern)` at the module level (e.g. `_COMPILED_PATTERNS`) and use `pattern.search(text)` for repeated substring matching, which yields a ~50% faster matching performance.
