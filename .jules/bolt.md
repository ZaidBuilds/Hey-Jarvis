## 2025-03-01 - Avoid redundant pyttsx3 initialization
**Learning:** Re-initializing `pyttsx3.init('sapi5')` inside the `speak()` function creates a severe performance bottleneck. Every call loads system drivers and creates COM objects, causing unnecessary latency before speech starts.
**Action:** Use lazy initialization (memoization) for the TTS engine so it is instantiated only once and reused across all `speak()` calls.
## 2024-05-08 - Optimize N+1 DB queries in tasks
**Learning:** `list_recent_tasks` and `list_approvals` were executing a separate SQL query for each task to fetch counts/task objects, causing N+1 query bottlenecks on the `jarvis.db` sqlite database. Using batch fetching and GROUP BY reduces queries from N to 1.
**Action:** Replace N+1 nested loop queries with a single batch `IN` query and map the results back to the original objects.
