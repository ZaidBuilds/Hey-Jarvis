# JARVIS Implementation Status

This file reflects the current layered repo layout. Older `engine/` paths are
retired, and legacy import locations now exist only as compatibility shims.

## Current Runtime Surface

### Dashboard runtime
- `Start.bat`
- `scripts/run.py --mode dashboard`
- `scripts/runtime/run.py`
- `jarvis/main.py`
- `frontend/`

### Service runtime
- `scripts/run.py --mode service`
- `scripts/runtime/service_run.py`
- `jarvis/service/voice_service.py`
- `jarvis/api/local_api.py`

### Verification and smoke tests
- `scripts/verify_setup.py`
- `scripts/runtime/verify_setup.py`
- `scripts/test_all_features.py`
- `scripts/testing/test_all_features.py`

## Main Capability Areas

### Voice layer
- `jarvis/voice/tts.py`
- `jarvis/voice/stt.py`
- `jarvis/voice/wakeword.py`
- `jarvis/voice/integration.py`

### Tool layer
- `jarvis/tools/system_control.py`
- `jarvis/tools/automation.py`
- `jarvis/tools/browser.py`
- `jarvis/tools/file_ops.py`

### Core runtime
- `jarvis/core/`
- `jarvis/runtime/`
- `jarvis/database/`

### Agent and model layer
- `jarvis/agents/`
- `jarvis/ai/`
- `jarvis/models/`

### Daily-life capability layer
- `jarvis/plugins/builtin/organizer.py`
- `jarvis/plugins/builtin/proactive_assistant.py`
- `jarvis/plugins/builtin/briefing.py`
- `jarvis/plugins/builtin/tasks.py`
- `jarvis/workflows/`

## Status Notes

- `Start.bat` is the primary Windows launcher and now supports dashboard, service, and verify modes.
- Script implementations are grouped under `scripts/runtime`, `scripts/testing`, and `scripts/setup`.
- Docs are grouped under `docs/architecture`, `docs/guides`, `docs/roadmap`, and `docs/archive`.
- `configs/project-structure.json` now records the high-level layer design.
- Legacy paths such as `jarvis.tts.tts` and `jarvis.system.system_control` still import correctly, but new code should use `jarvis.voice.*` and `jarvis.tools.*`.

## Recommended Docs

- `README.md` for quick start
- `HOW_TO_RUN.md` for launch modes
- `docs/architecture/REPO_MAP.md` for structure
- `research/reference-repos/EXTRACTION_MAP.md` for external feature mapping
- `docs/guides/TESTING.md` for test commands
