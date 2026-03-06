## 2025-03-01 - Avoid redundant pyttsx3 initialization
**Learning:** Re-initializing `pyttsx3.init('sapi5')` inside the `speak()` function creates a severe performance bottleneck. Every call loads system drivers and creates COM objects, causing unnecessary latency before speech starts.
**Action:** Use lazy initialization (memoization) for the TTS engine so it is instantiated only once and reused across all `speak()` calls.

## 2025-03-01 - Avoid excessive ADB process creation overhead
**Learning:** Spawning an `adb shell` process has significant overhead (~100-300ms). The `goback` function in `engine/helper.py` was looping 6 times, spawning 6 separate shell processes resulting in very slow UI automation. However, simply chaining keyevents without delays caused Android to drop inputs during UI transitions.
**Action:** When sequential ADB operations require delays, chain them within a single `adb shell` execution string using `&&` and `sleep` (e.g., `adb shell "input keyevent 4 && sleep 0.3 && input keyevent 4"`) to eliminate the overhead of process creation while preserving Android UI transition timings.