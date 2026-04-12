# Phase 02 Handoff

## Completed
- `scripts/run.py` is now the normalized launcher for:
  - dashboard mode
  - service mode
  - verification mode
- `scripts/service_run.py` now delegates to the normalized launcher.
- `scripts/verify_setup.py` is mode-aware and distinguishes dashboard versus
  service runtime requirements.
- `HOW_TO_RUN.md` now matches the implemented startup contract.

## Decisions
- Dashboard mode keeps Eel for now.
- Service mode is treated as a first-class runtime and no longer depends on the
  dashboard path.
- Verification is allowed to be strict for dashboard mode and permissive for
  service mode where dependencies are optional.

## Assumptions
- Dashboard mode still requires `eel`, `psutil`, and `pyautogui`.
- Service mode can start in a degraded form even when wake-word and audio extras
  are unavailable.
- Ollama access remains optional and may warn in restricted environments.

## Risks
- Service mode is structurally cleaner now, but the voice pipeline is still
  coupled to current legacy modules.
- Dashboard mode still relies on Eel and a browser bridge, so it is not yet the
  final architecture.
- Optional dependency warnings are still numerous because the repo has a broad
  feature surface.

## Commands to Reproduce
```bash
python scripts/verify_setup.py --mode dashboard
python scripts/verify_setup.py --mode service
python scripts/run.py --mode verify --verify-mode service
python scripts/test_all_features.py
```

## Next Phase
Phase 03 should separate the voice core from the frontend:
- explicit wake-word, STT, TTS, and orchestration boundaries
- structured tool contracts for command execution
- reduced dependence on direct frontend callbacks
