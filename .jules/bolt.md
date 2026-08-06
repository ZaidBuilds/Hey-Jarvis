## 2024-04-14 - Threading for Desktop Automation
**Learning:** Functions executing desktop automation via `pyautogui` or `os.system` along with `time.sleep` calls cause severe main-thread blocking, rendering the rest of the application or UI completely unresponsive during the entire automation sequence (e.g., waiting 5 seconds for an application to launch).
**Action:** Any long-running or sleep-dependent UI automation operations within assistant functions must be offloaded to a background worker using `threading.Thread(daemon=True)`. This preserves the responsiveness of the main application thread while the OS handles the delays.

## 2024-04-14 - PyAutoGUI Call Optimization
**Learning:** PyAutoGUI has a default global `PAUSE` setting (usually 0.1s) and introduces noticeable Python function call overhead. Using a Python loop to invoke `hotkey()` or `press()` multiple times multiplies both the call overhead and the forced pause time.
**Action:** Always replace Python-level loops of repeated identical keypresses (e.g., `for _ in range(n): pyautogui.press(key)`) with a single invocation of `pyautogui.press(key, presses=n)`. This reduces Python interpreter overhead and consolidates the execution path within the library.

## 2024-04-14 - PyAutoGUI Call Optimization
**Learning:** PyAutoGUI has a default global `PAUSE` setting (usually 0.1s) and introduces noticeable Python function call overhead. Using a Python loop to invoke `hotkey()` or `press()` multiple times multiplies both the call overhead and the forced pause time.
**Action:** Always replace Python-level loops of repeated identical keypresses (e.g., `for _ in range(n): pyautogui.press(key)`) with a single invocation of `pyautogui.press(key, presses=n)`. This reduces Python interpreter overhead and consolidates the execution path within the library.
