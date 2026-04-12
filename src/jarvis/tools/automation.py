"""
==========================================================================
  JARVIS PHASE 9/10: DESKTOP AUTOMATION & WORKFLOWS
  ──────────────────────────────────────────────────
  This module adds advanced macro support, clipboard integration, 
  and OS-level workflow automations.
  
  FEATURES:
  ─────────
  1. Clipboard Intelligence: Read text from clipboard and summarize.
  2. Smart Reminders: Create background threads to remind the user.
  3. Workflows/Macros: Execute multiple steps sequentially.
==========================================================================
"""

import time
import threading
from jarvis.core.command import speak
from jarvis.core.logger import logger, log_system_action
from jarvis.services.planner import create_note, create_reminder
from jarvis.tools.system_control import take_screenshot

def summarize_clipboard():
    """Reads text from the clipboard and uses the AI model to summarize it."""
    try:
        import pyperclip
    except ImportError:
        logger.error("pyperclip is not installed.")
        return "Sir, I do not have the python package 'pyperclip' installed to access the clipboard."
        
    copied_text = pyperclip.paste().strip()
    
    if not copied_text:
        return "Your clipboard is currently empty, Sir."
        
    if len(copied_text) < 10:
        return f"The clipboard only contains: {copied_text}. Not much to summarize."
        
    from jarvis.ai.features import _respond_ollama, _respond_groq, _respond_gemini
    from jarvis.config import AI_MODEL
    
    prompt = f"Summarize the following text extremely briefly:\n\n{copied_text}"
    speak("Analyzing clipboard contents, Sir.")
    
    try:
        if AI_MODEL == "ollama":
            summary = _respond_ollama(prompt)
        elif AI_MODEL == "groq":
            summary = _respond_groq(prompt)
        elif AI_MODEL == "gemini":
            summary = _respond_gemini(prompt)
        else:
            summary = "AI Model is not configured correctly."
            
        # Instead of speaking a massive paragraph, we'll return it which causes Jarvis to say it and print it.
        # But if it's too long, maybe we speak the first sentence.
        log_system_action("clipboard_summarized", {"text_length": len(copied_text)})
        return summary
    except Exception as e:
        logger.error(f"Clipboard summary failed: {e}")
        return "Failed to process the clipboard contents, Sir."

def background_reminder(minutes, task):
    """Wait in the background and then remind the user."""
    seconds = minutes * 60
    logger.info(f"⏰ Reminder set: '{task}' in {minutes} minutes.")
    time.sleep(seconds)
    
    # Play alert and speak
    import winsound
    try:
        winsound.Beep(1000, 400)
        winsound.Beep(1000, 400)
    except:
        pass
        
    speak(f"Sir, reminder: {task}")
    logger.info(f"⏰ Reminder triggered: '{task}'")

def set_reminder(minutes, task):
    """Create a persistent reminder tracked by the planner backend."""
    if minutes <= 0:
        return "I cannot set a reminder for the past, Sir."

    remind_at = time.time() + (int(minutes) * 60)
    create_reminder(task, time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(remind_at)), source="tool_executor")
    log_system_action("reminder_set", {"task": task, "minutes": minutes})
    return f"Reminder set for {minutes} minutes from now."

def execute_workflow(workflow_name):
    """
    Executes a predefined chain of commands.
    You can customize your own macros here.
    """
    workflow_name = workflow_name.lower().strip()

    from jarvis.services.proactivity import get_workflow_plan

    from jarvis.services.workflows import execute_workflow as execute_platform_workflow

    platform_run = execute_platform_workflow(workflow_name, source="tool_executor", dry_run=True)
    if platform_run.get("ok"):
        step_bits = " ".join(step["message"] for step in platform_run.get("steps")[:3] if step.get("message"))
        return f"{platform_run['title']}. {platform_run['summary']} {step_bits}".strip()

    workflow_plan = get_workflow_plan(workflow_name)
    if workflow_plan:
        apps = workflow_plan.get("launch_apps") or []
        if apps:
            from jarvis.tools.system_control import open_app

            for app_name in apps:
                try:
                    open_app(app_name)
                except Exception:
                    pass

        steps = " ".join(f"{index + 1}. {step}" for index, step in enumerate(workflow_plan.get("steps") or []))
        return f"{workflow_plan['headline']} {workflow_plan['summary']} {steps}".strip()

    if workflow_name in ["relax", "chill", "music", "spotify"]:
        speak("Opening Spotify for your relaxation, Sir.")
        from jarvis.tools.system_control import open_app
        open_app("spotify")
        return "Relax mode initiated."

    return f"I don't have a macro configured for '{workflow_name}' yet, Sir."

def smart_file_search(filename):
    """
    Searches common directories (Desktop, Documents, Downloads) for a specific file.
    """
    import os
    USER_PROFILE = os.environ.get("USERPROFILE") or os.environ.get("HOME")
    if not USER_PROFILE:
        return "Could not determine your user directory to search."
        
    search_dirs = []
    # Standard paths
    for folder in ["Desktop", "Documents", "Downloads"]:
        path = os.path.join(USER_PROFILE, folder)
        if os.path.isdir(path):
            search_dirs.append(path)
        # OneDrive paths
        onedrive_path = os.path.join(USER_PROFILE, "OneDrive", folder)
        if os.path.isdir(onedrive_path):
            search_dirs.append(onedrive_path)
    
    if not search_dirs:
        return "Could not find any search directories (Desktop, Documents, Downloads)."
    
    speak(f"Searching for {filename}, Sir.")
    found_files = []
    
    for directory in search_dirs:
        for root, _, files in os.walk(directory):
            for file in files:
                if filename.lower() in file.lower():
                    found_files.append(os.path.join(root, file))
                    if len(found_files) >= 3:
                        break
            if len(found_files) >= 3:
                break
        if len(found_files) >= 3:
            break
            
    if found_files:
        best_match = found_files[0]
        try:
            os.startfile(best_match)
            return f"Found and opened {os.path.basename(best_match)}."
        except:
            return f"Found {os.path.basename(best_match)}, but could not open it."
    else:
        return f"I couldn't find any file matching {filename} in your common folders."

def close_running_app(app_name):
    """Closes an actively running application by name using psutil."""
    import psutil
    speak(f"Terminating {app_name}.")
    
    app_name_lower = app_name.lower()
    terminated = 0
    
    for proc in psutil.process_iter(['pid', 'name']):
        try:
            # Check if name exactly matches or is contained
            if proc.info['name'] and app_name_lower in proc.info['name'].lower():
                proc.terminate()
                terminated += 1
        except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
            pass
            
    import time
    time.sleep(1) # Give it a chance to close
    
    if terminated > 0:
        log_system_action("close_application", {"app_name": app_name})
        return f"{app_name} has been closed, Sir."
    else:
        # Fallback to TaskKill on windows
        import os
        exit_code = os.system(f"taskkill /f /im {app_name}.exe")
        if exit_code == 0:
            return f"{app_name} has been closed."
        return f"I could not find any running application named {app_name}."

def save_quick_note(note_text):
    """Save a quick note to planner storage and keep the legacy text backup file."""
    import os
    from datetime import datetime
    
    USER_PROFILE = os.environ.get("USERPROFILE") or os.environ.get("HOME")
    
    # Check multiple possible Desktop paths (OneDrive, local, fallback)
    desktop_candidates = [
        os.path.join(USER_PROFILE, "Desktop"),
        os.path.join(USER_PROFILE, "OneDrive", "Desktop"),
        os.path.join(USER_PROFILE, "OneDrive - Personal", "Desktop"),
        os.path.join(USER_PROFILE, "Documents"),
    ]
    
    notes_path = None
    for candidate in desktop_candidates:
        if os.path.isdir(candidate):
            notes_path = os.path.join(candidate, "Jarvis_Notes.txt")
            break
    
    # Fallback to project data directory
    if not notes_path:
        os.makedirs("data/notes", exist_ok=True)
        notes_path = os.path.join("data", "notes", "Jarvis_Notes.txt")
    
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    
    try:
        create_note(note_text, source="tool_executor")
        with open(notes_path, "a", encoding="utf-8") as f:
            f.write(f"\n[{timestamp}] {note_text}")
        
        log_system_action("quick_note_saved", {"note_length": len(note_text)})
        return f"Note saved to {os.path.basename(os.path.dirname(notes_path))}, Sir."
    except Exception as e:
        logger.error(f"Failed to save note: {e}")
        return "I was unable to save the note."

def read_text_from_screen():
    """Takes a screenshot and uses Tesseract OCR to read the text."""
    try:
        import pytesseract
        from PIL import ImageGrab
    except ImportError:
        return "I need the pytesseract module installed to read the screen."
    
    # Needs valid tesseract installation
    speak("Scanning the screen.")
    try:
        # Check standard Windows tesseract paths
        tess_paths = [
            r"C:\Program Files\Tesseract-OCR\tesseract.exe",
            r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe"
        ]
        
        for p in tess_paths:
            import os
            if os.path.exists(p):
                pytesseract.pytesseract.tesseract_cmd = p
                break
                
        img = ImageGrab.grab()
        text = pytesseract.image_to_string(img).strip()
        
        if not text:
            return "I couldn't detect any readable text on the screen, Sir."
            
        return f"Here is what I read: {text}"
    except Exception as e:
        logger.error(f"OCR Failed: {e}")
        return "I encountered an error trying to read the screen. Tesseract-OCR may not be installed on your Windows machine."

