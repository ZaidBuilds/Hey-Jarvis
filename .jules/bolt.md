## 2025-03-01 - Avoid redundant pyttsx3 initialization
**Learning:** Re-initializing `pyttsx3.init('sapi5')` inside the `speak()` function creates a severe performance bottleneck. Every call loads system drivers and creates COM objects, causing unnecessary latency before speech starts.
**Action:** Use lazy initialization (memoization) for the TTS engine so it is instantiated only once and reused across all `speak()` calls.

## 2025-03-04 - Database Indexed lookups
**Learning:** `sys_command` and `web_command` are heavily queried by `name` when searching for an application or website to open in `openCommand` (via `engine/features.py`), yet lack indices. This causes sequential scans over the entire table on every app-open request.
**Action:** Add database indices on `sys_command(name)` and `web_command(name)` during database initialization to turn sequential scans (O(n)) into fast index lookups (O(log n)), improving lookup times by orders of magnitude on large tables.
