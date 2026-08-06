## 2024-07-04 - Optimize N+1 Queries in Task Listing
**Learning:** Found an N+1 query problem in `src/jarvis/brain/runtime.py:list_recent_tasks` where it queried artifact and approval counts per task. The backend uses SQLite, and executing hundreds of individual `SELECT COUNT(*)` queries is surprisingly slow compared to a single batched `IN` query.
**Action:** Replaced loop queries with a single batched query returning dictionaries, and included comments mapping to the BOLT OPTIMIZATION requirement.
