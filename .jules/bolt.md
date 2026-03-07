## 2025-03-01 - Avoid redundant pyttsx3 initialization
**Learning:** Re-initializing `pyttsx3.init('sapi5')` inside the `speak()` function creates a severe performance bottleneck. Every call loads system drivers and creates COM objects, causing unnecessary latency before speech starts.
**Action:** Use lazy initialization (memoization) for the TTS engine so it is instantiated only once and reused across all `speak()` calls.

## 2025-03-01 - Avoid sequential ADB process overhead
**Learning:** Spawning multiple `adb shell` processes introduces significant overhead (100-300ms per spawn). However, heavily reducing UI transition delays (e.g., from 1s to 0.3s) is risky due to older devices' slowness, and some Android toolbox/toybox implementations fail or crash on floating-point sleep numbers.
**Action:** For sequential ADB operations that require delays, chain them within a single `adb shell` execution string using `&&` and `sleep` (e.g., `adb shell "cmd1 && sleep 1 && cmd2"`) to maximize performance by avoiding process instantiation overhead without sacrificing UI stability. Keep integer-based sleep intervals.
