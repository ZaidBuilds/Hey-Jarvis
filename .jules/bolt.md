## 2025-03-01 - Avoid redundant pyttsx3 initialization
**Learning:** Re-initializing `pyttsx3.init('sapi5')` inside the `speak()` function creates a severe performance bottleneck. Every call loads system drivers and creates COM objects, causing unnecessary latency before speech starts.
**Action:** Use lazy initialization (memoization) for the TTS engine so it is instantiated only once and reused across all `speak()` calls.

## 2026-05-20 - Pre-compile Regex Patterns for Looped Permission/Smart Tools Checking
**Learning:** Checking commands against a large number of regex patterns inside of loops (like in `_is_dangerous_command` in `smart_tools.py` or `_dangerous_match` in `permissions.py`) by calling `re.search` repeatedly compiles the patterns on every iteration (even with some small internal caching via Python's `re`), which is a noticeable performance penalty and unoptimized.
**Action:** Pre-compile the regex strings with `re.compile()` into module-level lists or tuples to bypass repeated compilation latency, optimizing command checks to be much faster.