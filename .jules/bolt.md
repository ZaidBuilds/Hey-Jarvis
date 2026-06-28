## 2026-06-28 - Resolved N+1 queries in list_recent_tasks
**Learning:** Fetching related entities inside a loop in Python for a list of items inherently causes an N+1 performance bottleneck. In this specific application, `list_recent_tasks` fetched `task_artifacts` and `approval_requests` for every individual task separately.
**Action:** Always utilize an SQL `IN` clause to batch fetch related entities (like artifacts and approvals) in a single database query when mapping over a list of items, minimizing iteration time and DB round-trips.
