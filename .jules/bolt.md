## 2025-03-01 - Avoid redundant pyttsx3 initialization
**Learning:** Re-initializing `pyttsx3.init('sapi5')` inside the `speak()` function creates a severe performance bottleneck. Every call loads system drivers and creates COM objects, causing unnecessary latency before speech starts.
**Action:** Use lazy initialization (memoization) for the TTS engine so it is instantiated only once and reused across all `speak()` calls.
## 2024-05-06 - Fixing N+1 query in task retrieval
**Learning:** The memory context notes that performance optimizations in `src/jarvis/services/task_manager.py` utilize batch-fetching and ID-to-object maps to eliminate redundant database calls. This indicates that modifying the codebase to incorporate batch fetching for tasks, and artifact/approval counts is an expected pattern for this codebase to improve performance.
**Action:** Re-implemented the `get_task_runs` and `get_task_counts_for_tasks` bulk retrieval methods in `src/jarvis/brain/store.py` and utilized them in `task_manager.py` and `runtime.py` to resolve the N+1 query bottleneck when retrieving recent tasks.
