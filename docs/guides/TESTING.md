# Jarvis Testing Guide

## Fast Verification

Use this before or after changes to confirm the repo boots cleanly.

Windows default:

```powershell
.\Start.bat verify --verify-mode all
```

Other platforms:

```bash
python -m jarvis --mode verify --verify-mode all
```

## Full Python Feature Smoke Test

This exercises the internal modules more deeply than the startup verifier.

Windows:

```powershell
.\.venv-win\Scripts\python.exe scripts/test_all_features.py
```

WSL / bash:

```bash
./.venv-wsl/bin/python scripts/test_all_features.py
```

## Manual Dashboard Test

1. Start Jarvis with `.\Start.bat` on Windows, or `python -m jarvis` on WSL/Linux/macOS
2. Confirm the dashboard opens
3. Type a command in the chat box
4. Try `plan my day`
5. Try `remember that my keys are on the desk`
6. Confirm logs update under `logs/`

## Service Mode Test

Windows:

```powershell
.\Start.bat service
```

Then verify the local API:

```bash
curl http://127.0.0.1:8123/health
```
