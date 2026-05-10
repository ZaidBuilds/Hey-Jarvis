## 2025-03-01 - Avoid redundant pyttsx3 initialization
**Learning:** Re-initializing `pyttsx3.init('sapi5')` inside the `speak()` function creates a severe performance bottleneck. Every call loads system drivers and creates COM objects, causing unnecessary latency before speech starts.
**Action:** Use lazy initialization (memoization) for the TTS engine so it is instantiated only once and reused across all `speak()` calls.
## 2026-05-10 - Task batch-fetching eliminates N+1 query overhead
**Learning:** Functions like `list_tasks` and `list_approvals` in `src/jarvis/services/task_manager.py` invoke `_normalize_task` or iterate over results individually. Previously, this caused multiple sequential database calls (an N+1 query problem) when fetching parent tasks, artifact metadata, and related approval/artifact counts for each row, adding major latency.
**Action:** Use batch-fetching. Extract all needed IDs upfront (e.g. `parent_ids`, `task_run_ids`), run a single `IN (...)` SQL query (optionally using `GROUP BY` for counts), construct an ID-to-object dictionary map in memory, and hydrate the objects synchronously.
