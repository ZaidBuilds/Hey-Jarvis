## 2025-03-01 - Avoid redundant pyttsx3 initialization
**Learning:** Re-initializing `pyttsx3.init('sapi5')` inside the `speak()` function creates a severe performance bottleneck. Every call loads system drivers and creates COM objects, causing unnecessary latency before speech starts.
**Action:** Use lazy initialization (memoization) for the TTS engine so it is instantiated only once and reused across all `speak()` calls.
## 2026-05-02 - pyttsx3 SAPI5 Apartment Threading
**Learning:** When using  with the  driver on Windows, the underlying COM objects are tightly bound to the thread that creates them (Single-Threaded Apartment). Caching the  engine globally across multiple threads causes fatal  crashes.
**Action:** Always use  to cache  engines per-thread, ensuring fast reuse without COM marshalling violations.
## 2026-05-02 - pyttsx3 SAPI5 Apartment Threading
**Learning:** When using `pyttsx3` with the `sapi5` driver on Windows, the underlying COM objects are tightly bound to the thread that creates them (Single-Threaded Apartment). Caching the `pyttsx3` engine globally across multiple threads causes fatal `pywintypes.com_error` crashes.
**Action:** Always use `threading.local()` to cache `pyttsx3` engines per-thread, ensuring fast reuse without COM marshalling violations.
