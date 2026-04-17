import datetime
import os
import subprocess
import time
import logging

try:
    import pyautogui
except ImportError:
    pyautogui = None

try:
    import psutil
except ImportError:
    psutil = None

logger = logging.getLogger(__name__)

def _automation_unavailable():
    return "Automation features are unavailable. Please install pyautogui and psutil."

def list_running_apps():
    """List all running applications with visible windows."""
    if psutil is None:
        return _automation_unavailable()
    
    apps = set()
    for proc in psutil.process_iter(['name']):
        try:
            apps.add(proc.info['name'])
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue
    
    # Return top 15 for brevity
    sorted_apps = sorted(list(apps))[:15]
    return "Running apps: " + ", ".join(sorted_apps)

def system_info():
    """Get basic system stats."""
    if psutil is None:
        return _automation_unavailable()
    
    cpu = psutil.cpu_percent()
    ram = psutil.virtual_memory().percent
    return f"CPU Usage: {cpu}% | RAM Usage: {ram}%"

def battery_status():
    """Get battery percentage and state."""
    if psutil is None:
        return _automation_unavailable()
    
    battery = psutil.sensors_battery()
    if battery:
        percent = battery.percent
        plugged = "charging" if battery.power_plugged else "not charging"
        return f"Battery is at {percent} percent, {plugged}."
    return "I couldn't detect a battery on this device, Sir."

def ip_address():
    """Get the local IP address."""
    import socket
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return f"Your local IP address is {ip}."
    except Exception:
        return "Could not determine IP address. You might be offline."

def current_time():
    """Get the current time."""
    now = datetime.datetime.now()
    time_str = now.strftime("%I:%M %p")
    return f"The current time is {time_str}, Sir."

def current_date():
    """Get the current date."""
    now = datetime.datetime.now()
    date_str = now.strftime("%A, %B %d, %Y")
    return f"Today is {date_str}."

def calculate(expression):
    """Evaluate a simple math expression safely."""
    import re
    safe_pattern = re.compile(r'^[\d\s\+\-\*\/\.\(\)\%\^]+$')
    clean_expr = expression.replace('^', '**').replace('x', '*')
    
    if not safe_pattern.match(clean_expr):
        return "I can only calculate math expressions with numbers and basic operators."
    
    try:
        result = eval(compile(clean_expr, '<calc>', 'eval'), {"__builtins__": {}}, {})
        return f"The answer is {result}."
    except Exception:
        return "I couldn't calculate that. Please try a simpler expression."

def search_google(query):
    import webbrowser
    url = f"https://www.google.com/search?q={query.replace(' ', '+')}"
    webbrowser.open(url)
    return f"Searching Google for: {query}"

def search_youtube(query):
    import webbrowser
    url = f"https://www.youtube.com/results?search_query={query.replace(' ', '+')}"
    webbrowser.open(url)
    return f"Searching YouTube for: {query}"

def open_app(app_name):
    """
    Open a common application, search Desktop, or open URLs.
    """
    app_name = app_name.lower().strip()
    
    app_commands = {
        "notepad": "notepad.exe",
        "calculator": "calc.exe",
        "paint": "mspaint.exe",
        "wordpad": "wordpad.exe",
        "file explorer": "explorer.exe",
        "explorer": "explorer.exe",
        "task manager": "taskmgr.exe",
        "settings": "ms-settings:",
        "control panel": "control.exe",
        "command prompt": "cmd.exe",
        "cmd": "cmd.exe",
        "terminal": "wt.exe",
        "powershell": "powershell.exe",
        "snipping tool": "SnippingTool.exe",
        "magnifier": "magnify.exe",
        "device manager": "devmgmt.msc",
        "disk management": "diskmgmt.msc",
    }
    
    cmd = app_commands.get(app_name)
    
    if cmd:
        try:
            os.startfile(cmd)
            return f"Opening {app_name}, Sir."
        except Exception as e:
            return f"Could not open {app_name}: {e}"
    else:
        # Check if it's a URL
        if "." in app_name and ("/" in app_name or app_name.endswith((".com", ".org", ".net", ".io", ".edu"))):
            import webbrowser
            url = app_name if app_name.startswith("http") else f"https://{app_name}"
            webbrowser.open(url)
            return f"Opening website: {url}"

        # Try searching Desktop
        try:
            desktop_path = os.path.join(os.path.expanduser("~"), "Desktop")
            if os.path.exists(desktop_path):
                for filename in os.listdir(desktop_path):
                    if app_name.lower() in filename.lower():
                        os.startfile(os.path.join(desktop_path, filename))
                        return f"Opening {filename} from your Desktop, Sir."
        except Exception as e:
            logger.debug(f"Desktop search error: {e}")

        # Try opening with start command (works for many apps)
        try:
            subprocess.Popen(f'start {app_name}', shell=True)
            return f"Trying to open {app_name}, Sir."
        except:
            return f"I don't know how to open {app_name}. Try giving me the full name or extension."

def type_text(text):
    if pyautogui is None:
        return _automation_unavailable()
    time.sleep(0.5)
    pyautogui.write(text, interval=0.02)
    return f"Typed: {text}"

def organize_desktop():
    """
    Automated Desktop Cleanup:
    Sorts files on the user's Desktop into categorized folders.
    """
    desktop_path = os.path.join(os.path.expanduser("~"), "Desktop")
    if not os.path.exists(desktop_path):
        return "I couldn't find your Desktop folder, Sir."

    categories = {
        "Images": [".jpg", ".jpeg", ".png", ".gif", ".bmp"],
        "Documents": [".pdf", ".docx", ".txt", ".xlsx", ".pptx", ".md"],
        "Installers": [".exe", ".msi"],
        "Archives": [".zip", ".rar", ".7z"],
        "Scripts": [".py", ".js", ".bat", ".ps1", ".sh"]
    }

    count = 0
    for filename in os.listdir(desktop_path):
        filepath = os.path.join(desktop_path, filename)
        if os.path.isdir(filepath):
            continue
        
        ext = os.path.splitext(filename)[1].lower()
        for category, extensions in categories.items():
            if ext in extensions:
                cat_dir = os.path.join(desktop_path, category)
                os.makedirs(cat_dir, exist_ok=True)
                try:
                    os.rename(filepath, os.path.join(cat_dir, filename))
                    count += 1
                except:
                    pass
                break
    
    if count == 0:
        return "Your Desktop is already pristine, Sir."
    return f"Desktop organized! I moved {count} files into their respective folders, Sir."


if __name__ == "__main__":
    print("Testing System Control Module...")
    print(current_time())
    print(current_date())
    print(battery_status())
    print(calculate('25 * 4 + 10'))

def take_screenshot():
    """Takes a screenshot and saves it to the local filesystem."""
    try:
        if pyautogui is None:
            return "Cannot take screenshot: pyautogui is not installed."

        timestamp = time.strftime("%Y%m%d-%H%M%S")
        filename = f"screenshot_{timestamp}.png"
        filepath = os.path.join(os.path.expanduser("~"), "Desktop", filename)

        pyautogui.screenshot(filepath)
        return f"Screenshot saved to {filepath}"
    except Exception as e:
        logger.error(f"Failed to take screenshot: {e}")
        return "Failed to take screenshot."
