## 2025-03-01 - Avoid redundant pyttsx3 initialization
**Learning:** Re-initializing `pyttsx3.init('sapi5')` inside the `speak()` function creates a severe performance bottleneck. Every call loads system drivers and creates COM objects, causing unnecessary latency before speech starts.
**Action:** Use lazy initialization (memoization) for the TTS engine so it is instantiated only once and reused across all `speak()` calls.

## 2025-03-01 - Optimizing string filtering by converting filter lists to sets
**Learning:** In string filtering functions like `remove_words`, iterating over each word and checking if it's in a list of words to remove using `word in filter_list` leads to O(N * M) performance due to O(M) list traversals for each membership check. This can be a bottleneck when the input strings or filter lists grow.
**Action:** Convert the `words_to_remove` list to a `set` (applying required transformations like `lower()`) *before* the loop. Set membership checks are O(1) on average, drastically dropping the overall time complexity from O(N * M) to O(N).
