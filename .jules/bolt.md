## 2025-03-01 - Avoid redundant pyttsx3 initialization
**Learning:** Re-initializing `pyttsx3.init('sapi5')` inside the `speak()` function creates a severe performance bottleneck. Every call loads system drivers and creates COM objects, causing unnecessary latency before speech starts.
**Action:** Use lazy initialization (memoization) for the TTS engine so it is instantiated only once and reused across all `speak()` calls.

## 2025-03-05 - Avoid O(N) list traversals in string filtering
**Learning:** The `remove_words` utility repeatedly checked for membership against a list (`words_to_remove`), which creates an O(N) lookup for every word in the user's input string. In speech assistants, where commands are parsed and filtered heavily, this compounds to O(N*M) time complexity.
**Action:** Always convert "stop word" lists or removal dictionaries to a `set()` before iterating over the input string, reducing the membership check to O(1) and overall string filtering complexity to O(N).
