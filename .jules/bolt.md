## 2025-03-01 - Avoid redundant pyttsx3 initialization
**Learning:** Re-initializing `pyttsx3.init('sapi5')` inside the `speak()` function creates a severe performance bottleneck. Every call loads system drivers and creates COM objects, causing unnecessary latency before speech starts.
**Action:** Use lazy initialization (memoization) for the TTS engine so it is instantiated only once and reused across all `speak()` calls.

## 2026-06-18 - Fix N+1 database queries in list_recent_tasks
**Learning:** The `list_recent_tasks` function in `src/jarvis/brain/runtime.py` suffered from an N+1 query problem by fetching artifact counts and approval requests for each individual task in a loop.
**Action:** Instead of calling database methods per task in a loop, extract the `task_ids` into a list and make batched requests using a `WHERE task_run_id IN (...)` clause to get all required counts in a single query.
