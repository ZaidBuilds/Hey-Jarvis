# How To Run Jarvis

Jarvis has been significantly simplified. All complicated bash logic and powershell bypassing requirements have been bundled into a single launcher.

## Standard Usage

Just launch the provided batch file from your terminal or by double-clicking it in File Explorer:
```cmd
.\Start.bat
```

The launcher also accepts the other supported runtime modes:
```cmd
.\Start.bat service
.\Start.bat verify --verify-mode all
python -m jarvis
python -m jarvis --mode service
python -m jarvis --mode verify --verify-mode all
```

### What does it do?
The `Start.bat` script automatically:
1. Detects if you have the `.venv-win` virtual environment. If not, it creates it.
2. Installs the small core runtime set from `requirements-runtime.txt` so startup works on modern Python versions, including Python 3.14.
3. Configures the environment path and runs the selected Jarvis runtime mode automatically.

`requirements.txt` still contains older optional and experimental packages. The automated launcher intentionally does not install that full legacy set during startup.

### Runtime Modes
- `.\Start.bat`
  Starts the dashboard UI mode.
- `.\Start.bat service`
  Starts the headless service mode with the local API and offline-first runtime path.
- `.\Start.bat verify --verify-mode all`
  Verifies dashboard mode and service mode dependencies before launch.
- `python -m jarvis`
  Starts the same normalized runtime directly from Python.

## Requirements
- Python 3.9+ (Make sure it is added to your Windows PATH)
- (Optional but Recommended) Install [Ollama](https://ollama.com) and run `ollama pull gemma2:2b` for lighting-fast local AI interactions. If Ollama isn't installed, it falls back to the Cloud using Google GenAI API.

That's all you need! Enjoy the new Agentic Jarvis.
