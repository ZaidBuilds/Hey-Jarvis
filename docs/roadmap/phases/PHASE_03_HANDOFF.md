# Phase 03 Handoff

## Completed
- Added a dedicated UI bridge in `jarvis/runtime/ui_bridge.py`.
- Added a shared voice orchestrator in `jarvis/runtime/voice_orchestrator.py`.
- Added structured command execution results in `jarvis/core/command.py`.
- Updated wake-word flow to route through the orchestrator.
- Updated the local API to use structured command execution metadata.
- Updated streaming response UI updates to use the UI bridge.

## Decisions
- `allCommands()` remains as the compatibility entrypoint for the frontend.
- `process_command()` is now the structured runtime/API entrypoint.
- Wake-word and global hotkey offline listening now share one execution path.

## Assumptions
- Service callers may still want spoken responses from the host machine.
- Eel remains the frontend transport for now, but core voice paths should not
  depend on raw `eel.*` calls directly.

## Risks
- Core command routing is still large and centralized.
- UI-specific data functions in `jarvis/ai/features.py` still talk directly to
  the frontend transport.
- This phase reduces coupling, but it does not yet split command handlers into a
  proper tool bus.

## Commands to Reproduce
```bash
python scripts/test_all_features.py
python scripts/verify_setup.py --mode service
python scripts/run.py --mode verify --verify-mode service
python3 - <<'PY'
from jarvis.core.command import process_command
print(process_command('what time is it', source='smoke', emit_ui=False))
PY
```

## Next Phase
Phase 04 should turn the router into a real tool platform:
- break large command branches into permissioned tool units
- add structured tool metadata and execution boundaries
- start aligning plugin/tool contracts with the future LiveKit and OVOS paths
