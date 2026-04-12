"""
Run JARVIS in headless service mode (offline-first).

Usage (PowerShell):
  $env:JARVIS_VOICE_MODE="offline"
  python scripts/service_run.py
"""
import os
import sys

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from scripts.runtime import run as jarvis_run

if __name__ == "__main__":
    os.environ.setdefault("JARVIS_SERVICE_MODE", "true")
    os.environ.setdefault("JARVIS_VOICE_MODE", "offline")
    raise SystemExit(jarvis_run.main(["--mode", "service"]))
