# Jarvis: Your Agentic AI Assistant

Welcome to the new and improved **Jarvis** ecosystem—a fully local, privacy-first, agentic AI assistant powered by Google's Gemma models and specifically optimized to act as a seamless desktop companion.

## 🌟 What's New?
Jarvis has been completely rebuilt from a generic text-assistant into a highly capable "Agent" that can take autonomous actions on your computer.

1. **Gemma 4 Intelligence:** Replaced standard models with state-of-the-art **Gemma 4** (`gemma4` & `gemma2:2b` variants). Jarvis now thinks faster, follows complex multi-step instructions, and runs smoothly even on an 8GB RAM system through optimized model priorities.
2. **Command Deck UI:** The active dashboard is now a dark control-room style interface with a dedicated voice stage, live chat feed, runtime panels, and system metrics instead of the older cluttered metrics layout.
3. **Agentic Smart Tools:** Built with 10 native Python tools replacing legacy `claude_brain.py` subprocess hacks. 
    - 🌐 **Web Searching:** Real-time web-fetch and DuckDuckGo integrations.
    - 💻 **System Control:** Sandboxed PowerShell execution to automate Windows tasks.
    - 📁 **File Management:** Read, create, and comprehensively search files.
    - 🏗️ **Builder Mode:** Tell Jarvis to "Build me a python calculator" and it automatically bootstraps projects into your `projects/` directory.
4. **Service Mode + Local API:** Jarvis can now run headless with an authenticated local API for companion clients, automation, and phone/desktop control paths.
5. **Operator Runtime:** The repo includes an approval-aware task runtime with specialist manifests, persisted tasks, artifacts, and multi-step execution primitives.

---

## 🚀 Quickstart

We've removed the old multi-launcher sprawl and normalized startup around one Windows launcher plus one Python entrypoint.

Just run:
```bash
.\Start.bat
```

**That's literally it.**
The batch file will automatically:
- Create a Python virtual environment (`.venv-win`) if one doesn't exist.
- Install the core runtime dependencies from `requirements-runtime.txt`.
- Boot up the Jarvis engine and launch the active command-deck dashboard on your screen.

The automated launcher intentionally skips the full legacy `requirements.txt` install during startup because that file still contains older optional packages that are not reliable on modern Python versions like 3.14.

### Other Launch Modes

The same launcher also supports the other runtime surfaces already present in the repo:

```bash
.\Start.bat service
.\Start.bat verify --verify-mode all
python -m jarvis
python -m jarvis --mode service
python -m jarvis --mode verify --verify-mode all
```

- `service` starts the headless local API + offline-first runtime.
- `verify` checks dashboard mode, service mode, or both before launch.
- `python -m jarvis` is the canonical Python entrypoint when you do not want shell wrappers.

### Cloud AI vs Local Models
Jarvis natively searches for `gemma2:2b` running locally on your Ollama server. Don't have Ollama running? No problem. Jarvis will automatically fall back to **Google AI Studio (Cloud Gemma 4)** so you never lose connection to your assistant!

---

## Folders & Architecture

- `jarvis/`: The core brains of the operation. Contains AI routing, tool execution, and the Python system backend.
- `frontend/`: The active HTML/CSS/JS command deck driving the Jarvis dashboard.
- `scripts/`: Bootloader sequence scripts triggered internally by `Start.bat`.
- `docs/`: Architecture notes, roadmap phases, and implementation status.
- `research/`: External reference-repo notes and extraction guidance for features inspired by cloud/external source projects.
- `projects/`: The directory where Jarvis automatically builds new applications when you ask him to build a project.

*Built with Python, Eel, Bootstrap, and Gemma.*
