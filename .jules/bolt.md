## 2025-03-01 - Avoid redundant pyttsx3 initialization
**Learning:** Re-initializing `pyttsx3.init('sapi5')` inside the `speak()` function creates a severe performance bottleneck. Every call loads system drivers and creates COM objects, causing unnecessary latency before speech starts.
**Action:** Use lazy initialization (memoization) for the TTS engine so it is instantiated only once and reused across all `speak()` calls.

## 2026-03-12 - O(1) set lookups vs O(N) list traversals in filtering
**Learning:** Using a list `in` check inside a list comprehension (e.g. `word in list_of_words_to_remove`) creates an O(M * N) bottleneck where M is the number of items to filter and N is the size of the filter list.
**Action:** Always convert the filter list to a `set` first when performing repetitive membership tests to achieve O(1) lookups and O(M + N) overall complexity.
