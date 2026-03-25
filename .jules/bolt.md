## 2025-03-01 - Avoid redundant pyttsx3 initialization
**Learning:** Re-initializing `pyttsx3.init('sapi5')` inside the `speak()` function creates a severe performance bottleneck. Every call loads system drivers and creates COM objects, causing unnecessary latency before speech starts.
**Action:** Use lazy initialization (memoization) for the TTS engine so it is instantiated only once and reused across all `speak()` calls.

## 2025-03-25 - Optimize HTML string generation
**Learning:** In Javascript engines string concatenation using `+=` inside loops creates intermediate strings and can cause performance/memory bottlenecks especially for large tables or heavy DOM rendering. Building arrays of strings and joining them using `.join('')` performs faster and reduces GC pressure.
**Action:** Use array `push` and `.join('')` approach instead of string concatenation inside loops.
