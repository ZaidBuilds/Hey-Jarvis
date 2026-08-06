## 2025-03-01 - Avoid redundant pyttsx3 initialization
**Learning:** Re-initializing `pyttsx3.init('sapi5')` inside the `speak()` function creates a severe performance bottleneck. Every call loads system drivers and creates COM objects, causing unnecessary latency before speech starts.
**Action:** Use lazy initialization (memoization) for the TTS engine so it is instantiated only once and reused across all `speak()` calls.

## 2026-06-26 - Fix N+1 query in list_recent_tasks
**Learning:** Found N+1 queries being executed in list_recent_tasks for artifacts and approvals counts.
**Action:** Replaced iterative counts with batched fetch methods get_task_artifacts_counts and get_task_approvals_counts using IN clauses.
