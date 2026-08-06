## 2025-03-01 - Avoid redundant pyttsx3 initialization
**Learning:** Re-initializing `pyttsx3.init('sapi5')` inside the `speak()` function creates a severe performance bottleneck. Every call loads system drivers and creates COM objects, causing unnecessary latency before speech starts.
**Action:** Use lazy initialization (memoization) for the TTS engine so it is instantiated only once and reused across all `speak()` calls.

## 2026-04-29 - Avoid N+1 database queries on related records
**Learning:** Retrieving relational object metadata by performing multiple scalar database queries within an iteration loop over base query results severely bottlenecks list operations, dramatically increasing execution times as list sizes grow.
**Action:** Utilize batch SQL querying (e.g., `WHERE foreign_key IN (...) GROUP BY foreign_key`) within repository methods to fetch all necessary relational metadata in O(1) queries, then correlate the aggregated metadata to the base entities in memory.
