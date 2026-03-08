## 2025-03-01 - Avoid redundant pyttsx3 initialization
**Learning:** Re-initializing `pyttsx3.init('sapi5')` inside the `speak()` function creates a severe performance bottleneck. Every call loads system drivers and creates COM objects, causing unnecessary latency before speech starts.
**Action:** Use lazy initialization (memoization) for the TTS engine so it is instantiated only once and reused across all `speak()` calls.

## 2025-03-01 - Android ADB Optimization (Process Overhead)
**Learning:** Spawning multiple `adb shell` processes introduces significant overhead (100-300ms per spawn). For sequential ADB operations that require delays between commands, executing them individually creates severe performance bottlenecks.
**Action:** Chain ADB commands together using `&&` and `sleep` within a single `adb shell` execution string (e.g., `adb shell "cmd1 && sleep 1 && cmd2"`). This eliminates process spawn overhead while preserving Android UI transition timings.
