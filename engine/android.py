import subprocess
import time
import re
import shlex

class AndroidController:
    def __init__(self, adb_path="adb"):
        self.adb_path = adb_path

    def run_command(self, command):
        """Runs an ADB command and returns the output."""
        try:
            if isinstance(command, str):
                args = shlex.split(command)
            else:
                args = command

            full_command = [self.adb_path] + args

            result = subprocess.run(
                full_command,
                capture_output=True,
                text=True,
                timeout=10
            )
            return result.stdout.strip()
        except subprocess.TimeoutExpired:
            print("ADB command timed out")
            return ""
        except FileNotFoundError:
            print("ADB executable not found. Please install ADB and add it to your PATH.")
            return ""
        except Exception as e:
            print(f"Error running ADB command: {e}")
            return ""

    def connect(self):
        """Connects to the device via TCP/IP."""
        print("Disconnecting old connections...")
        self.run_command("disconnect")

        print("Setting up connected device...")
        self.run_command("tcpip 5555")
        time.sleep(3) # Wait for restart

        # Get IP address
        # We need to run this command and parse output
        # `adb shell ip addr show wlan0`
        ip_output = self.run_command(["shell", "ip", "addr", "show", "wlan0"])

        # Look for inet <ip>/<mask
        ip_match = re.search(r"inet\s+(\d+\.\d+\.\d+\.\d+)", ip_output)

        if ip_match:
            ip = ip_match.group(1)
            print(f"Connecting to device with IP {ip}...")
            connect_output = self.run_command(f"connect {ip}")
            print(connect_output)
            return True
        else:
            print("Could not find device IP address. Make sure device is connected via USB first and has wlan0 interface.")
            return False

    def shell(self, command):
        # command can be string or list
        if isinstance(command, str):
            args = shlex.split(command)
        else:
            args = command
        return self.run_command(["shell"] + args)

    def input_text(self, text):
        # Escape spaces and special characters is tricky in ADB shell.
        # "input text" takes a single argument string where spaces are %s
        text = text.replace(" ", "%s")
        # Also need to escape quotes if present?
        text = text.replace('"', '\\"')
        self.shell(f'input text "{text}"')

    def keyevent(self, key_code):
        self.shell(f"input keyevent {key_code}")

    def tap(self, x, y):
        self.shell(f"input tap {x} {y}")

# Global instance
android = AndroidController()
