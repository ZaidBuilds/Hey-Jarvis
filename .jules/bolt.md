## 2025-03-01 - Avoid redundant pyttsx3 initialization
**Learning:** Re-initializing `pyttsx3.init('sapi5')` inside the `speak()` function creates a severe performance bottleneck. Every call loads system drivers and creates COM objects, causing unnecessary latency before speech starts.
**Action:** Use lazy initialization (memoization) for the TTS engine so it is instantiated only once and reused across all `speak()` calls.
## 2026-06-01 - [N+1 DB bottleneck fix]
**Learning:** Found N+1 bottleneck when loading task lists and approval lists via the `list_tasks` and `list_approvals` endpoints in `jarvis.services.task_manager`. For 100 items, `list_tasks` required ~0.24s and `list_approvals` took ~0.08s due to looping DB fetches.
**Action:** Replaced O(N) DB calls with batch endpoints using parameterized SQL `IN` statements (avoiding SQL injection). Reduced list overhead drastically: `list_tasks` now at 0.16s (~33% faster), `list_approvals` at 0.004s (~95% faster) for n=100.
