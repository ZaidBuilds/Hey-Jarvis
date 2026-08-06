import json
import os
from urllib.parse import quote
import re
import sqlite3
import struct
import subprocess
import time
import webbrowser
from jarvis.audio.tts import _play_audio
from jarvis.utils.eel_compat import eel

try:
    import pyaudio
except ImportError:
    pyaudio = None

try:
    import pyautogui
except ImportError:
    pyautogui = None
from jarvis.core.command import speak
from jarvis.core.interactive import question_broker
from jarvis.config import (
    ASSISTANT_NAME, GEMINI_API_KEY, GOOGLE_AI_API_KEY, LLM_KEY,
    AI_MODEL, OLLAMA_URL, GEMMA4_CLOUD_MODEL
)
from jarvis.core.memory import memory   # ← Phase 1: Conversation Memory
from jarvis.ai.ollama_runtime import resolve_ollama_model
from jarvis.services.observability import get_command_history, get_observability_metrics, get_observability_snapshot
from jarvis.services import mcp as mcp_runtime
from jarvis.services.clients import get_client_registry_snapshot
from jarvis.services.platform import get_platform_snapshot
from jarvis.services.planner import get_planner_snapshot
from jarvis.services.proactivity import get_proactive_snapshot
from jarvis.services.scheduler import cancel_job, list_jobs, schedule_job
from jarvis.services.snapshot import get_runtime_snapshot
from jarvis.services.status import get_runtime_status, set_runtime_ollama_model
from jarvis.services.task_manager import (
    get_session_catalog,
    get_task,
    get_task_output,
    list_approvals,
    list_tasks,
    resume_conversation_session,
    stop_task,
)
from jarvis.core.tool_catalog import get_tool_catalog
from jarvis.brain import interrupt_session, mark_idle, mark_listening
from jarvis.skills.invoker import invoke_skill
from jarvis.skills.loader import list_skills

try:
    import pywhatkit as kit
except ImportError:
    kit = None

try:
    import pvporcupine
except ImportError:
    pvporcupine = None

from jarvis.utils.helper import extract_yt_term, markdown_to_text, remove_words

con = sqlite3.connect("data/database/jarvis.db")
cursor = con.cursor()

# Ensure all tables exist
cursor.execute("CREATE TABLE IF NOT EXISTS sys_command (id INTEGER PRIMARY KEY, name VARCHAR(100), path VARCHAR(1000))")
cursor.execute("CREATE TABLE IF NOT EXISTS web_command (id INTEGER PRIMARY KEY, name VARCHAR(100), url VARCHAR(1000))")
cursor.execute("CREATE TABLE IF NOT EXISTS contacts (id INTEGER PRIMARY KEY, name VARCHAR(200), mobile_no VARCHAR(255), email VARCHAR(255), address VARCHAR(255))")
cursor.execute("CREATE TABLE IF NOT EXISTS info (name VARCHAR(100), designation VARCHAR(50), mobileno VARCHAR(40), email VARCHAR(200), city VARCHAR(300))")
con.commit()


# ============================================================
#  STARTUP SOUND
# ============================================================
@eel.expose
def playAssistantSound():
    """
    Play a short optional UI cue.

    UI sounds are disabled by default because the dashboard should stay calm.
    """
    if os.getenv("JARVIS_UI_SOUNDS", "0").strip().lower() not in {"1", "true", "yes", "on"}:
        return

    music_path = os.path.join("frontend", "assets", "audio", "start_sound.mp3")
    try:
        if os.path.exists(music_path):
            _play_audio(music_path)
            return
    except Exception as e:
        print(f"[SOUND] File playback failed: {e}")

    # Fallback: simple beep (Windows only)
    try:
        import sys as _sys
        if _sys.platform == "win32":
            import winsound  # type: ignore
            winsound.Beep(880, 110)
            winsound.Beep(1320, 90)
    except Exception as e:
        print(f"[SOUND] Beep fallback failed: {e}")


# ============================================================
#  OPEN APPS / WEBSITES
# ============================================================
def openCommand(query):
    query = query.replace(ASSISTANT_NAME, "")
    query = query.replace("open", "")
    query = query.lower()

    app_name = query.strip().rstrip('?!. ')

    if app_name != "":
        try:
            cursor.execute(
                'SELECT path FROM sys_command WHERE name IN (?)', (app_name,))
            results = cursor.fetchall()

            if len(results) != 0:
                speak("Opening " + query)
                os.startfile(results[0][0])

            elif len(results) == 0:
                cursor.execute(
                    'SELECT url FROM web_command WHERE name IN (?)', (app_name,))
                results = cursor.fetchall()

                if len(results) != 0:
                    speak("Opening " + query)
                    webbrowser.open(results[0][0])

                else:
                    # Smart fallback for common websites
                    web_aliases = {
                        "youtube": "https://www.youtube.com",
                        "yt": "https://www.youtube.com",
                        "google": "https://www.google.com",
                        "facebook": "https://www.facebook.com",
                        "instagram": "https://www.instagram.com",
                        "github": "https://www.github.com",
                        "gmail": "https://mail.google.com"
                    }
                    if app_name in web_aliases:
                        speak("Opening " + app_name)
                        webbrowser.open(web_aliases[app_name])
                    else:
                        speak("Attempting to open " + app_name)
                        try:
                            os.system('start ' + app_name)
                        except:
                            speak("I don't know how to open " + app_name)
        except Exception as e:
            print(f"[OPEN] Error: {e}")
            speak("Something went wrong while opening that")


# ============================================================
#  YOUTUBE PLAYBACK
# ============================================================
def PlayYoutube(query):
    search_term = extract_yt_term(query)
    if search_term:
        if kit is None:
            speak("YouTube playback requires pywhatkit. Install dependencies first.")
            return
        speak("Playing " + search_term + " on YouTube")
        kit.playonyt(search_term)
    else:
        speak("Couldn't understand what to play on YouTube")


# ============================================================
#  HOTWORD DETECTION (Wake Word)
# ============================================================
def hotword():
    """Listen for 'Jarvis' or 'Alexa' wake word using Porcupine."""
    if pvporcupine is None or pyaudio is None:
        print("⚠️  Hotword detection disabled (pvporcupine or pyaudio not installed)")
        print("    You can still use the mic button in the UI to talk to Jarvis.")
        return

    porcupine = None
    paud = None
    audio_stream = None
    try:
        porcupine = pvporcupine.create(keywords=["jarvis", "alexa"])
        paud = pyaudio.PyAudio()
        audio_stream = paud.open(
            rate=porcupine.sample_rate,
            channels=1,
            format=pyaudio.paInt16,
            input=True,
            frames_per_buffer=porcupine.frame_length
        )

        print("🎧 Hotword detection active — say 'Jarvis' or 'Alexa'")

        while True:
            keyword = audio_stream.read(porcupine.frame_length)
            keyword = struct.unpack_from("h" * porcupine.frame_length, keyword)

            keyword_index = porcupine.process(keyword)

            if keyword_index >= 0:
                print("🔥 Hotword detected!")
                import pyautogui as autogui
                autogui.keyDown("win")
                autogui.press("j")
                time.sleep(2)
                autogui.keyUp("win")

    except Exception as e:
        print(f"[HOTWORD] Error: {e}")
    finally:
        if porcupine is not None:
            porcupine.delete()
        if audio_stream is not None:
            audio_stream.close()
        if paud is not None:
            paud.terminate()


# ============================================================
#  CONTACTS & MESSAGING
# ============================================================
def findContact(query):
    words_to_remove = [ASSISTANT_NAME, 'make', 'a', 'to', 'phone',
                       'call', 'send', 'message', 'wahtsapp', 'video']
    query = remove_words(query, words_to_remove)

    try:
        query = query.strip().lower()
        cursor.execute(
            "SELECT mobile_no FROM contacts WHERE LOWER(name) LIKE ? OR LOWER(name) LIKE ?",
            ('%' + query + '%', query + '%')
        )
        results = cursor.fetchall()
        print(results[0][0])
        mobile_number_str = str(results[0][0])

        if not mobile_number_str.startswith('+91'):
            mobile_number_str = '+91' + mobile_number_str

        return mobile_number_str, query
    except:
        speak('Contact not found')
        return 0, 0


def whatsApp(mobile_no, message, flag, name):
    if pyautogui is None:
        speak("Desktop automation is unavailable because pyautogui is not installed.")
        return

    if flag == 'message':
        target_tab = 12
        jarvis_message = "Message sent successfully to " + name
    elif flag == 'call':
        target_tab = 7
        message = ''
        jarvis_message = "Calling " + name
    else:
        target_tab = 6
        message = ''
        jarvis_message = "Starting video call with " + name

    encoded_message = quote(message)
    whatsapp_url = f"whatsapp://send?phone={mobile_no}&text={encoded_message}"
    full_command = f'start "" "{whatsapp_url}"'

    subprocess.run(full_command, shell=True)
    time.sleep(5)
    subprocess.run(full_command, shell=True)

    pyautogui.hotkey('ctrl', 'f')

    for i in range(1, target_tab):
        pyautogui.hotkey('tab')

    pyautogui.hotkey('enter')
    speak(jarvis_message)


# ============================================================
#  AI RESPONSE — Ollama (Local), Groq (Cloud), or Gemini (Cloud)
# ============================================================
def ai_respond(query):
    """
    Send query to AI and speak the response.

    AI ROUTING:
    ───────────
    gemma4       → Ollama (local Gemma 4, free)
    gemma4_cloud → Google AI Studio (cloud Gemma 4, free tier)
    ollama       → Any Ollama model (local, free)
    gemini       → Google Gemini via Google AI Studio (cloud, free tier)

    Fallback chain: Ollama → Gemma 4 Cloud → Gemini
    """
    query = query.replace(ASSISTANT_NAME, "").strip()

    if not query:
        speak("I didn't catch that. Could you say it again?")
        return

    # ── Step 1: Add user's message to memory ──
    memory.add_user_message(query)

    model_to_use = AI_MODEL

    # ── Step 2: Route to the right AI backend ──
    if model_to_use in ("gemma4", "ollama"):
        _respond_ollama(query)
    elif model_to_use == "gemma4_cloud":
        if GOOGLE_AI_API_KEY:
            _respond_gemma4_cloud(query)
        else:
            speak("No Google AI API key. Trying local Gemma 4 instead.")
            _respond_ollama(query)
    elif model_to_use == "gemini":
        if GEMINI_API_KEY or LLM_KEY:
            _respond_gemini(query)
        else:
            speak("No Gemini API key. Trying Ollama instead.")
            _respond_ollama(query)
    else:
        _respond_ollama(query)


def _respond_ollama(query):
    """
    Use Ollama local AI (Gemma 4 by default).
    """
    import urllib.request
    import json as json_lib

    try:
        model_name, model_source, _ = resolve_ollama_model()
        print(f"🤖 Asking Ollama ({model_name}) locally via {model_source} for: {query}...")

        payload = json_lib.dumps({
            "model": model_name,
            "messages": memory.get_messages(),
            "stream": False,
            "options": {
                "temperature": 0.7,
                "num_predict": 200
            }
        }).encode('utf-8')

        req = urllib.request.Request(
            f"{OLLAMA_URL}/api/chat",
            data=payload,
            headers={'Content-Type': 'application/json'}
        )

        with urllib.request.urlopen(req, timeout=60) as resp:
            result = json_lib.loads(resp.read().decode('utf-8'))

        response = result.get('message', {}).get('content', '').strip()

        if not response:
            print("⚠️ Ollama returned an empty string")
            speak("I'm sorry Sir, my thoughts are a bit cluttered. Could you repeat that?")
            return

        response = markdown_to_text(response)
        print(f"💬 JARVIS: {response}")

        memory.add_assistant_message(response)
        speak(response)

    except Exception as e:
        print(f"❌ Ollama error: {e}")
        speak("Sir, the local AI link is unresponsive. Switching to cloud backup.")
        if GOOGLE_AI_API_KEY:
            _respond_gemma4_cloud(query)
        elif GEMINI_API_KEY or LLM_KEY:
            _respond_gemini(query)
        else:
            speak("No backup AI is configured. Please start Ollama.")


# Cache client to reuse HTTP connections and reduce initialization latency
_gemma_client_instance = None

def _respond_gemma4_cloud(query):
    """Use Google Gemma 4 via Google AI Studio (free tier)."""
    global _gemma_client_instance
    try:
        from google import genai

        if _gemma_client_instance is None:
            api_key = GOOGLE_AI_API_KEY
            if not api_key:
                speak("No Google AI API key configured.")
                return

            _gemma_client_instance = genai.Client(api_key=api_key)

        client = _gemma_client_instance
        print(f"🤖 Asking Gemma 4 Cloud ({GEMMA4_CLOUD_MODEL})...")

        # Build context from memory
        history = memory.get_messages()
        context = "\n".join([f"{m['role']}: {m['content']}" for m in history])

        response = client.models.generate_content(
            model=GEMMA4_CLOUD_MODEL,
            contents=context,
        )

        filter_text = markdown_to_text(response.text)
        print(f"💬 JARVIS: {filter_text}")

        memory.add_assistant_message(filter_text)
        speak(filter_text)

    except Exception as e:
        print(f"❌ Gemma 4 Cloud error: {e}")
        speak("Cloud AI had trouble. Let me try another way.")
        _respond_ollama(query)


# Cache model instance to avoid re-initialization cost per invocation
_gemini_model_instance = None

def _respond_gemini(query):
    """Use Google Gemini API (legacy) — also uses conversation memory."""
    global _gemini_model_instance
    try:
        import google.generativeai as genai

        if _gemini_model_instance is None:
            api_key = GEMINI_API_KEY or LLM_KEY
            if not api_key:
                speak("No Gemini API key configured.")
                return

            genai.configure(api_key=api_key)
            _gemini_model_instance = genai.GenerativeModel("gemini-2.0-flash")

        model = _gemini_model_instance

        print("🤖 Asking Gemini...")

        history = memory.get_messages()
        context = "\n".join([f"{m['role']}: {m['content']}" for m in history])

        response = model.generate_content(context)

        filter_text = markdown_to_text(response.text)
        print(f"💬 JARVIS: {filter_text}")

        memory.add_assistant_message(filter_text)
        speak(filter_text)

    except Exception as e:
        print(f"❌ Gemini error: {e}")
        speak("Sorry, I couldn't process that right now.")



# ============================================================
#  LEGACY chatBot (kept for reference, replaced by ai_respond)
# ============================================================
def chatBot(query):
    """Legacy HuggingChat — deprecated, use ai_respond() instead."""
    print("⚠️ chatBot() is deprecated. Using ai_respond() instead.")
    ai_respond(query)


# ============================================================
#  ANDROID AUTOMATION
# ============================================================
def makeCall(name, mobileNo):
    mobileNo = mobileNo.replace(" ", "")
    speak("Calling " + name)
    command = 'adb shell am start -a android.intent.action.CALL -d tel:' + mobileNo
    os.system(command)


def sendMessage(message, mobileNo, name):
    from jarvis.utils.helper import replace_spaces_with_percent_s, goback, keyEvent, tapEvents, adbInput
    message = replace_spaces_with_percent_s(message)
    mobileNo = replace_spaces_with_percent_s(mobileNo)
    speak("Sending message")
    goback(4)
    time.sleep(1)
    keyEvent(3)
    tapEvents(136, 2220)
    tapEvents(819, 2192)
    adbInput(mobileNo)
    tapEvents(601, 574)
    tapEvents(390, 2270)
    adbInput(message)
    tapEvents(957, 1397)
    speak("Message sent successfully to " + name)


# ============================================================
#  SETTINGS / DATABASE COMMANDS (Eel-exposed)
# ============================================================
@eel.expose
def assistantName():
    return ASSISTANT_NAME


@eel.expose
def personalInfo():
    try:
        cursor.execute("SELECT * FROM info")
        results = cursor.fetchall()
        jsonArr = json.dumps(results[0])
        eel.getData(jsonArr)
        return 1
    except:
        print("No personal data found")


@eel.expose
def updatePersonalInfo(name, designation, mobileno, email, city):
    cursor.execute("SELECT COUNT(*) FROM info")
    count = cursor.fetchone()[0]

    if count > 0:
        cursor.execute(
            '''UPDATE info
               SET name=?, designation=?, mobileno=?, email=?, city=?''',
            (name, designation, mobileno, email, city)
        )
    else:
        cursor.execute(
            '''INSERT INTO info (name, designation, mobileno, email, city)
               VALUES (?, ?, ?, ?, ?)''',
            (name, designation, mobileno, email, city)
        )

    con.commit()
    personalInfo()
    return 1


@eel.expose
def displaySysCommand():
    cursor.execute("SELECT * FROM sys_command")
    results = cursor.fetchall()
    jsonArr = json.dumps(results)
    eel.displaySysCommand(jsonArr)
    return 1


@eel.expose
def deleteSysCommand(id):
    cursor.execute("DELETE FROM sys_command WHERE id = ?", (id,))
    con.commit()


@eel.expose
def addSysCommand(key, value):
    cursor.execute(
        '''INSERT INTO sys_command VALUES (?, ?, ?)''', (None, key, value))
    con.commit()


@eel.expose
def displayWebCommand():
    cursor.execute("SELECT * FROM web_command")
    results = cursor.fetchall()
    jsonArr = json.dumps(results)
    eel.displayWebCommand(jsonArr)
    return 1


@eel.expose
def addWebCommand(key, value):
    cursor.execute(
        '''INSERT INTO web_command VALUES (?, ?, ?)''', (None, key, value))
    con.commit()


@eel.expose
def deleteWebCommand(id):
    cursor.execute("DELETE FROM web_command WHERE Id = ?", (id,))
    con.commit()


@eel.expose
def displayPhoneBookCommand():
    cursor.execute("SELECT * FROM contacts")
    results = cursor.fetchall()
    jsonArr = json.dumps(results)
    eel.displayPhoneBookCommand(jsonArr)
    return 1


@eel.expose
def deletePhoneBookCommand(id):
    cursor.execute("DELETE FROM contacts WHERE Id = ?", (id,))
    con.commit()


@eel.expose
def InsertContacts(Name, MobileNo, Email, City):
    cursor.execute(
        '''INSERT INTO contacts VALUES (?, ?, ?, ?, ?)''', (None, Name, MobileNo, Email, City))
    con.commit()


# ============================================================
#  LIVE STATS HUD — System metrics for frontend polling
# ============================================================
@eel.expose
def get_system_stats():
    """
    Return live system metrics for the dashboard HUD.
    Called by frontend every 3 seconds via eel.get_system_stats().
    
    Returns dict:
      { cpu: int, ram: int, battery: int|null, disk: int }
    """
    try:
        import psutil

        cpu   = int(psutil.cpu_percent(interval=0.1))
        ram   = int(psutil.virtual_memory().percent)
        disk  = int(psutil.disk_usage('/').percent)

        batt = None
        try:
            battery = psutil.sensors_battery()
            if battery:
                batt = int(battery.percent)
        except Exception:
            pass

        return {
            "cpu":     cpu,
            "ram":     ram,
            "battery": batt,
            "disk":    disk,
        }
    except Exception as e:
        print(f"[HUD] Stats error: {e}")
        return {"cpu": 0, "ram": 0, "battery": None, "disk": 0}


@eel.expose
def get_runtime_status_ui():
    return get_runtime_status()


@eel.expose
def get_runtime_snapshot_ui():
    return get_runtime_snapshot()


@eel.expose
def get_tool_catalog_ui():
    return get_tool_catalog()


@eel.expose
def set_runtime_model_ui(model_name):
    try:
        return {"ok": True, "runtime": set_runtime_ollama_model(model_name)}
    except ValueError as e:
        return {"ok": False, "error": str(e)}
    except Exception as e:
        return {"ok": False, "error": str(e)}


@eel.expose
def get_command_history_ui(limit=10):
    try:
        return get_command_history(limit=max(1, min(int(limit), 50)))
    except Exception:
        return []


@eel.expose
def get_observability_metrics_ui(window_hours=24):
    try:
        return get_observability_metrics(window_hours=max(1, min(int(window_hours), 168)))
    except Exception:
        return {"window_hours": 24, "total_commands": 0, "success_count": 0, "failure_count": 0, "denied_count": 0, "approval_count": 0, "success_rate": 0.0, "avg_duration_ms": 0, "source_breakdown": [], "top_actions": []}


@eel.expose
def get_observability_snapshot_ui(limit=10, window_hours=24):
    try:
        return get_observability_snapshot(
            limit=max(1, min(int(limit), 50)),
            window_hours=max(1, min(int(window_hours), 168)),
        )
    except Exception:
        return {"metrics": get_observability_metrics_ui(window_hours), "history": []}


@eel.expose
def get_planner_snapshot_ui(task_limit=5, reminder_limit=5, note_limit=4, agenda_limit=6):
    try:
        return get_planner_snapshot(
            task_limit=max(1, min(int(task_limit), 20)),
            reminder_limit=max(1, min(int(reminder_limit), 20)),
            note_limit=max(1, min(int(note_limit), 12)),
            agenda_limit=max(1, min(int(agenda_limit), 20)),
        )
    except Exception:
        return {"tasks": {"pending_count": 0, "items": []}, "reminders": {"pending_count": 0, "items": []}, "notes": {"count": 0, "items": []}, "agenda": {"items": []}, "contacts": {"count": 0, "items": []}}


@eel.expose
def get_proactive_snapshot_ui():
    try:
        return get_proactive_snapshot()
    except Exception:
        return {"period": "unknown", "headline": "--", "summary": "No proactive data available.", "priority_items": [], "suggestions": [], "agenda_preview": [], "generated_at": ""}


@eel.expose
def get_client_registry_ui(limit=6):
    try:
        return get_client_registry_snapshot(limit=max(1, min(int(limit), 20)))
    except Exception:
        return {"summary": {"window_hours": 24, "total_clients": 0, "active_clients": 0, "blocked_clients": 0, "trusted_clients": 0, "local_clients": 0, "control_clients": 0, "assist_clients": 0}, "clients": []}


@eel.expose
def get_platform_snapshot_ui(event_limit=6, run_limit=4):
    try:
        return get_platform_snapshot(
            event_limit=max(1, min(int(event_limit), 20)),
            run_limit=max(1, min(int(run_limit), 20)),
        )
    except Exception:
        return {
            "summary": {
                "integration_count": 0,
                "available_integration_count": 0,
                "workflow_template_count": 0,
                "recent_workflow_run_count": 0,
                "recent_event_count": 0,
            },
            "integrations": {"summary": {}, "providers": []},
            "workflows": {"summary": {}, "templates": [], "recent_runs": []},
            "events": {"summary": {"recent_event_count": 0, "top_event_types": []}, "items": []},
        }


@eel.expose
def voice_listening_started_ui(reason="browser_mic"):
    return mark_listening(source="ui", client_id="dashboard", reason=str(reason or "browser_mic"))


@eel.expose
def voice_listening_finished_ui(reason="browser_idle"):
    return mark_idle(source="ui", client_id="dashboard", reason=str(reason or "browser_idle"))


@eel.expose
def interrupt_voice_session_ui(reason="manual_interrupt"):
    return interrupt_session(source="ui", client_id="dashboard", reason=str(reason or "manual_interrupt"))


@eel.expose
def get_managed_tasks_ui(limit=8, status=""):
    try:
        return list_tasks(limit=max(1, min(int(limit), 50)), status=str(status or "").strip() or None)
    except Exception:
        return {"summary": {"total": 0, "pending_approvals": 0}, "tasks": []}


@eel.expose
def get_task_detail_ui(task_id):
    try:
        return get_task(task_id)
    except Exception:
        return None


@eel.expose
def get_task_output_ui(task_id):
    try:
        return get_task_output(task_id)
    except Exception:
        return {"task": None, "outputs": [], "artifacts": []}


@eel.expose
def stop_task_ui(task_id):
    try:
        return stop_task(task_id)
    except Exception:
        return None


@eel.expose
def get_approvals_ui(limit=8, status=""):
    try:
        return list_approvals(limit=max(1, min(int(limit), 50)), status=str(status or "").strip() or None)
    except Exception:
        return {"summary": {"total": 0, "pending": 0}, "approvals": []}


@eel.expose
def get_sessions_ui(limit=8):
    try:
        return get_session_catalog(limit=max(1, min(int(limit), 50)))
    except Exception:
        return {"summary": {"total_sessions": 0}, "sessions": []}


@eel.expose
def resume_session_ui(session_id):
    try:
        return resume_conversation_session(str(session_id or "").strip())
    except Exception:
        return None


@eel.expose
def get_skills_ui():
    try:
        skills = list_skills()
        return {"summary": {"skill_count": len(skills)}, "items": skills}
    except Exception:
        return {"summary": {"skill_count": 0}, "items": []}


@eel.expose
def invoke_skill_ui(skill_name, args="", session_id=None, wait=False):
    try:
        return invoke_skill(
            str(skill_name or "").strip(),
            args=str(args or "").strip(),
            session_id=str(session_id or "").strip() or None,
            source="ui",
            wait=bool(wait),
        )
    except Exception as e:
        return {"ok": False, "error": str(e)}


@eel.expose
def get_scheduler_ui():
    try:
        return list_jobs()
    except Exception:
        return {"summary": {"total_jobs": 0, "active_jobs": 0}, "jobs": []}


@eel.expose
def schedule_job_ui(prompt, interval_seconds, recurring=True, session_id=None, task_type="schedule", skill_name=None):
    try:
        return schedule_job(
            str(prompt or "").strip(),
            int(interval_seconds),
            recurring=bool(recurring),
            session_id=str(session_id or "").strip() or None,
            task_type=str(task_type or "schedule").strip() or "schedule",
            skill_name=str(skill_name or "").strip() or None,
        )
    except Exception as e:
        return {"ok": False, "error": str(e)}


@eel.expose
def cancel_scheduled_job_ui(job_id):
    try:
        return cancel_job(str(job_id or "").strip())
    except Exception:
        return None


@eel.expose
def get_mcp_ui():
    try:
        servers = mcp_runtime.list_servers()
        resources = mcp_runtime.list_resources()
        return {
            "summary": {
                "server_count": servers["summary"]["server_count"],
                "resource_count": resources["summary"]["resource_count"],
            },
            "servers": servers["servers"],
            "resources": resources["resources"],
        }
    except Exception:
        return {"summary": {"server_count": 0, "resource_count": 0}, "servers": [], "resources": []}


@eel.expose
def get_pending_questions_ui():
    try:
        pending = question_broker.list_pending()
        return {"summary": {"pending_count": len(pending)}, "pending": pending}
    except Exception:
        return {"summary": {"pending_count": 0}, "pending": []}


@eel.expose
def answer_question_ui(question_id, response):
    try:
        return question_broker.answer(str(question_id or "").strip(), str(response or "").strip())
    except Exception:
        return None

