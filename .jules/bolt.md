## 2025-03-01 - Avoid redundant pyttsx3 initialization
**Learning:** Re-initializing `pyttsx3.init('sapi5')` inside the `speak()` function creates a severe performance bottleneck. Every call loads system drivers and creates COM objects, causing unnecessary latency before speech starts.
**Action:** Use lazy initialization (memoization) for the TTS engine so it is instantiated only once and reused across all `speak()` calls.
## 2026-06-22 - Avoid N+1 queries in list endpoints
**Learning:** In endpoints that list multiple entities (like `list_recent_tasks`), fetching counts for related items (artifacts, approvals) inside a loop creates an N+1 query problem, severely impacting database performance and response time.
**Action:** Use batched database queries with `IN (...)` and `GROUP BY` to fetch related counts for all parent entities in a single database round-trip.
