
## 2024-05-24 - [TTS Engine Initialization Latency]
**Learning:** Instantiating `pyttsx3.init('sapi5')` on every call to `speak()` causes significant latency because starting the SAPI5 COM object is expensive. The library is designed to have the engine reused.
**Action:** Always implement a lazy-loaded global caching mechanism for `pyttsx3.init()` so it is only loaded once, and reuse the instance for all subsequent `say()` and `runAndWait()` calls.
