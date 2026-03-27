import os
import sys

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from engine.helper import adbInput

# Inject a malicious command to create a file
malicious_payload = 'hello"; touch "injected.txt'

print("Attempting to run adbInput with payload...")
try:
    # If the system does not have adb installed, subprocess.run with shell=False
    # will raise a FileNotFoundError (which means it's safe). If it does have adb,
    # it will try to run `adb shell input text 'hello"; touch "injected.txt'`,
    # passing it cleanly without executing the command injection.
    adbInput(malicious_payload)
except FileNotFoundError:
    print("adb command not found, which is expected if adb is not installed.")
except Exception as e:
    print(f"Another error occurred: {e}")

# Check if the file was created
if os.path.exists("injected.txt"):
    print("FAIL: The file injected.txt was created, the vulnerability still exists.")
    os.remove("injected.txt")
    sys.exit(1)
else:
    print("SUCCESS: The file injected.txt was not created, vulnerability mitigated.")
    sys.exit(0)
