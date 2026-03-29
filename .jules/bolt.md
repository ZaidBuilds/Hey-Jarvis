## 2025-03-01 - Avoid redundant pyttsx3 initialization
**Learning:** Re-initializing `pyttsx3.init('sapi5')` inside the `speak()` function creates a severe performance bottleneck. Every call loads system drivers and creates COM objects, causing unnecessary latency before speech starts.
**Action:** Use lazy initialization (memoization) for the TTS engine so it is instantiated only once and reused across all `speak()` calls.

## 2026-03-29 - Avoid redundant SQLite connections
**Learning:** Initializing a new `sqlite3.connect("jarvis.db")` inside `engine/features.py` when a shared connection already exists in `engine/db.py` causes redundant I/O, increases memory footprint, and creates potential database locking/concurrency conflicts when multiple parts of the app access the same SQLite database.
**Action:** Export and reuse the single global `con` and `cursor` objects from `engine/db.py` across the codebase instead of instantiating new connections per module.
