from unittest.mock import patch
import time

def slow_loop():
    import pyautogui
    for i in range(1, 12):
        pyautogui.hotkey('tab')

def fast_press():
    import pyautogui
    pyautogui.press('tab', presses=11)

with patch('pyautogui.hotkey') as mock_hotkey, patch('pyautogui.press') as mock_press:
    start = time.time()
    slow_loop()
    print("Loop mock took:", time.time() - start)

    start = time.time()
    fast_press()
    print("Press mock took:", time.time() - start)
