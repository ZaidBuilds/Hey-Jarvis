## 2025-03-01 - Avoid redundant pyttsx3 initialization
**Learning:** Re-initializing `pyttsx3.init('sapi5')` inside the `speak()` function creates a severe performance bottleneck. Every call loads system drivers and creates COM objects, causing unnecessary latency before speech starts.
**Action:** Use lazy initialization (memoization) for the TTS engine so it is instantiated only once and reused across all `speak()` calls.
## 2025-05-19 - psutil.cpu_percent synchronous blocking
**Learning:** `psutil.cpu_percent(interval=0.1)` blocks the main thread synchronously for the given interval (e.g., 100ms) to measure CPU usage over that period. When used in a frequently polled endpoint (like a live HUD stats route), this adds significant cumulative latency.
**Action:** Use `psutil.cpu_percent(interval=None)` for polled endpoints. It instantly returns the CPU usage since the last call without blocking, offloading the measurement window to the polling interval itself.
